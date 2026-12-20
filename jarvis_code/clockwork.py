"""Local speech commands. All persisted instants are UTC epoch seconds."""
import re
import time
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
import secrets

ZONE=ZoneInfo("Asia/Yekaterinburg")
LABEL={"alarm":"Будильник","timer":"Таймер","sleep":"Таймер сна","remind":"Напоминание"}
WEEK="понедельник вторник среда четверг пятница суббота воскресенье".split()
NUM={s:i for i,s in enumerate("ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split())}
NUM.update(одна=1,одну=1,две=2,двадцать=20,тридцать=30,сорок=40,пятьдесят=50,шестьдесят=60,девяносто=90)
def numbers(s):
    out=[]
    for token in s.split():
        if token in NUM and 1<=NUM[token]<=9 and out and out[-1] in ("20","30","40","50","60","90"):
            out[-1]=str(int(out[-1])+NUM[token])
        else:out.append(str(NUM.get(token,token)))
    return " ".join(out)

def duration(s):
    s=numbers(s)
    s=re.sub(r"\b(?:полчаса|пол часа)\b","30 минут",s)
    s=s.replace("полтора часа","90 минут").replace("час с половиной","90 минут").replace("четверть часа","15 минут")
    total=0
    for m in re.finditer(r"\b(?:(\d{1,5}) )?(час(?:а|ов)?|минут(?:у|ы|а)?|секунд(?:у|ы|а)?)\b",s):
        if not m[1] and m[2] not in ("час","минуту","секунду"):return 0
        total+=int(m[1] or "1")*{"ч":3600,"м":60,"с":1}[m[2][0]]
    return total if 0<total<=604800 else 0

def when(s,now,days):
    s=numbers(s)
    if "через " in s:
        delta=duration(s.split("через ",1)[1])
        return now+delta if delta and not days else None
    local=datetime.fromtimestamp(now,ZONE)
    s=s.replace("полночь","0 00").replace("полдень","12 00")
    m=re.search(r"\b(?:в|на|будильник|завтра|сегодня|будням|ежедневно) (\d{1,2})(?: час(?:а|ов)?)?(?: (\d{1,2}))?\b",s)
    if not m:return
    h,minute=int(m[1]),int(m[2] or 0)
    if h>23 or minute>59:return
    if "вечера" in s.split() or "дня" in s.split():
        if h<12:h+=12
    if h==12 and "ночи" in s:h=0
    dt=local.replace(hour=h,minute=minute,second=0,microsecond=0)
    if "послезавтра" in s:dt+=timedelta(days=2)
    elif "завтра" in s:dt+=timedelta(days=1)
    if "сегодня" in s and dt<=local:return
    while dt<=local or (days and dt.weekday() not in days):dt+=timedelta(days=1)
    return int(dt.timestamp())

def fmt(sec):
    h,r=divmod(max(0,int(sec)),3600)
    m,s=divmod(r,60)
    return " ".join(f"{n} {unit}" for n,unit in [(h,"ч."),(m,"мин."),(s,"сек.")] if n) or "0 секунд"

def stamp(ts):
    return datetime.fromtimestamp(ts,ZONE).strftime("%d.%m в %H:%M")

def split_phrase(raw):
    if not re.search(r"\b(?:таймер|будильник|разбуди|засеки|буди)\b",raw,re.I):
        return raw,""
    parts=re.split(r"""(?:\s+|,\s*)(?:(?:и\s+)?(?:со?\s+(?:текстом|фразой|сообщением|словами)|(?:скажи|произнеси|озвучь|напомни|говори)(?:\s+мне)?|фраза|текст)\b[: ,—-]*|и\s+(?=[а-яёa-z«"])(?!(?:пол|четверт|[а-яё]+\s+(?:секунд|минут|час))))""",raw,maxsplit=1,flags=re.I)
    if len(parts)==1:
        parts=re.split(r'[,.:—] +(?=[«"])',raw,maxsplit=1)
    if len(parts)==1:return raw,""
    return parts[0],parts[1].strip(' «»".,').strip()

def timer_command(s, items, now, phrase):
    if s in ("сколько осталось до будильника", "через сколько будильник",
             "сколько до подъема", "сколько осталось спать"):
        alarms = [x["at"] for x in items if x["kind"] == "alarm" and x["at"] > now]
        return "До подъёма "+fmt(min(alarms)-now) if alarms else "Нет предстоящих будильников."

    timers = [x for x in items if x["kind"] == "timer"]
    def named(name):
        return [x for x in timers if x.get("name") == name] if name else timers

    create = re.fullmatch(r"(?:(?:поставь|заведи|запусти|установи) )?таймер (.{1,40}?) на (.+)", s)
    if create and create[1] != "сна":
        name, span = create.groups()
        if named(name):
            return "Такой таймер уже есть. Выбери другое имя."
        if name in ("все", "последний", "сна", "последние") or name.startswith("на "):
            return "Выбери другое имя таймера."
        seconds = duration(span)
        if not seconds or len(items)>=32 or len(phrase)>200:
            return "Не удалось создать таймер. Проверь длительность, число сигналов и длину фразы."
        items.append(dict(kind="timer", name=name, at=now+seconds, days=[],
                          text=phrase or "Таймер "+name+". Время вышло.", id=secrets.token_hex(8)))
        return "Таймер "+name+" на "+fmt(seconds)

    query = re.fullmatch(r"(сколько осталось на таймере|проверь таймер|отмени таймер|отключи таймер) (.+)", s)
    if query and query[2]!="сна":
        matches=named(query[2])
        if len(matches)!=1:
            return "Такой таймер не найден."
        if query[1].startswith("от"):
            items.remove(matches[0])
            return "Таймер "+query[2]+" отменён."
        return "Таймер "+query[2]+". Осталось "+fmt(matches[0]["at"]-now)

    edit = re.fullmatch(r"(продли|сократи|увеличь|уменьши) таймер(?: (.+?))? на (.+)",s)
    add = re.fullmatch(r"(добавь к таймеру|убери с таймера) (.+)",s)
    if edit or add:
        action,name,span=edit.groups() if edit else (add[1],None,add[2])
        matches=[x for x in named(name) if x["at"]>now and not x.get("ring")]
        if not matches:return "Нет подходящего таймера."
        if len(matches)>1:return "Уточни имя таймера."
        seconds=duration(span)
        if action in ("сократи","уменьши","убери с таймера"):seconds=-seconds
        remaining=matches[0]["at"]-now+seconds
        if not seconds or not 0<remaining<=604800:
            return "Время не изменено. Остаток должен быть больше нуля и не больше семи дней."
        matches[0]["at"]=now+remaining
        return "Осталось "+fmt(remaining)
    return None


def schedule(s,items,now,phrase=""):
    if s in ("который час","сколько времени","время","какое сейчас время","какой сегодня день","какое сегодня число","сегодняшняя дата","какая сегодня дата"):
        dt=datetime.fromtimestamp(now,ZONE)
        return f"Сегодня {WEEK[dt.weekday()]}, {dt:%d.%m.%Y}. Сейчас {dt:%H:%M}."
    active=[x for x in items if x.get("ring")]
    if active and (s in ("стоп","хватит","выключи","останови","отключи сигнал","выключи сигнал","я проснулся","я проснулась") or s.startswith(("отложи","еще ","перенеси на "))):
        if s.startswith(("отложи","еще ","перенеси")):
            delay=duration(s) or (300 if s=="отложи" else 0)
            if not delay:return "На сколько минут отложить? Повтори команду целиком."
            for x in active:
                x.pop("ring");x["at"]=now+delay
            return "Откладываю на "+fmt(delay)
        for x in active:items.remove(x)
        return "Сигнал выключен."
    if re.match(r"^(не |зачем |как |почему |что такое |расскажи )",s):return None
    response=timer_command(s,items,now,phrase)
    if response is not None:return response
    sleep=bool(re.match(r"^(?:выключи|отключи|погаси) (?:телевизор|тв|экран) (?:через|в) ",s) or "таймер сна" in s)
    kind=("sleep" if sleep else "remind" if re.search(r"\bнапом(?:ни|инан)",s) else "alarm" if re.search(r"\b(?:будильник|разбуди|будить|буди)",s) else "timer" if "таймер" in s or s.startswith("засеки ") else None)
    if not kind:return None
    selected=sorted((x for x in items if x["kind"]==kind),key=lambda x:x["at"])
    label=LABEL[kind]
    if re.match(r"^(?:отмени|отключи|убери|сними|удали|выключи|останови|сбрось) ",s) and not re.match(r"^(?:выключи|отключи) (?:телевизор|тв|экран) ",s):
        if not selected:return label+" не установлен."
        if "все " in s: targets=selected
        elif "последн" in s:targets=[next(x for x in reversed(items) if x in selected)]
        else:
            targets=[x for x in selected if x.get("ring")] or selected
            if len(targets)>1:return "Установлено несколько. Скажи, например, отмени последний таймер или отмени все таймеры."
            if re.search(r"\d| завтра| на | в ",s):return "Для отмены скажи: отмени "+label.lower()+"."
        for x in targets:items.remove(x)
        return "Отключено."
    if re.search(r"\b(?:сколько|какие|какой|когда|осталось|список|покажи|проверь|есть ли|во сколько)\b",s) and not s.startswith("напомни "):
        if not selected:return label+" не установлен."
        return "; ".join(label+" "+(fmt(x["at"]-now) if kind in ("timer","sleep") else stamp(x["at"]))+" "+x.get("text","") for x in selected[:6])
    if not re.match(r"^(?:(?:поставь|поставить|запусти|заведи|установи|включи|создай|выстави|включить) |таймер|будильник|засеки |разбуди |буди |напомни |напоминание |выключи |отключи |погаси )",s):
        return "Уточни команду и время."
    days=[]
    if "по будням" in s or "рабочие дни" in s:days=list(range(5))
    elif "выходным" in s:days=[5,6]
    elif "кажд" in s or "ежедневно" in s:days=list(range(7))
    for idx,word in enumerate(WEEK):
        if re.search(r"\b"+word.rstrip("ае") + r"(?:а|у|е|ам|ям)?\b",s):
            days=[idx];break
    repeated=any(x in s for x in ("кажд","ежедневно","по будням","по выходным","рабочие дни"," по "))
    if kind in ("timer","sleep") and not (kind=="sleep" and " в " in s):
        seconds=duration(s)
        due=now+seconds if seconds else None
    else:due=when(s,now,days)
    if not due:return "Не понял время. Скажи: таймер на пять минут или разбуди меня завтра в семь утра."
    if len(items)>=32:return "Уже есть 32 сигнала. Сначала отмени ненужные."
    text=phrase
    if len(text)>200:return "Фраза слишком длинная. Сократи до двухсот символов."
    if kind=="remind" and not phrase:
        text=re.sub(r"^(?:напомни|напоминание)(?: мне)? ","",s)[:150]
        text=re.sub(r"^через .+?(?:минут[уы]?|час(?:а|ов)?|секунд[уы]?) ","",text)
    entry=dict(kind=kind,at=due,days=days if repeated else [],text=text)
    if any(all(x.get(k)==v for k,v in entry.items()) for x in items):return "Такой сигнал уже установлен."
    items.append(dict(entry,id=secrets.token_hex(8)))
    repeat={5:" по будням",2:" по выходным",7:" каждый день",1:" еженедельно"}.get(len(entry["days"]),"")
    return label+repeat+" "+("на "+fmt(due-now) if kind in ("timer","sleep") else stamp(due))+(". Фраза сохранена." if phrase else ".")

def tick(items,now):
    fired=[]
    for x in items[:]:
        if x.get("ring"):
            if now>=x["ring"]:items.remove(x)
            continue
        if x["at"]>now:continue
        if x["days"]:
            dt=datetime.fromtimestamp(x["at"],ZONE)
            while dt.timestamp()<=now or dt.weekday() not in x["days"]:dt+=timedelta(days=1)
            items.append(dict(x,at=int(dt.timestamp()),id=secrets.token_hex(8)))
            x["days"]=[]
        if now-x["at"]>180:
            items.remove(x);continue
        fired.append(x.copy())
        if x["kind"]=="sleep":items.remove(x)
        else:x["ring"]=now+(120 if x["kind"]=="alarm" else 45)
    return fired
