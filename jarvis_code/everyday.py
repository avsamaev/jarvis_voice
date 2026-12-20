"""Offline date, unit and household calculations on normalized Russian speech."""
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import re
from zoneinfo import ZoneInfo
from .clockwork import WEEK, ZONE, fmt, numbers

CITIES = {
    "москве":"Europe/Moscow", "санкт петербурге":"Europe/Moscow", "питере":"Europe/Moscow",
    "перми":"Asia/Yekaterinburg", "чайковском":"Asia/Yekaterinburg", "екатеринбурге":"Asia/Yekaterinburg",
    "новосибирске":"Asia/Novosibirsk", "владивостоке":"Asia/Vladivostok", "калининграде":"Europe/Kaliningrad",
    "токио":"Asia/Tokyo", "лондоне":"Europe/London", "париже":"Europe/Paris", "нью йорке":"America/New_York",
    "пекине":"Asia/Shanghai", "дубае":"Asia/Dubai", "стамбуле":"Europe/Istanbul", "бангкоке":"Asia/Bangkok",
}
MONTHS="января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
UNITS={}
for group,scale,names in [
    ("length",1,"метр метра метров метры м"),("length",1000,"километр километра километров километры км"),
    ("length",".01","сантиметр сантиметра сантиметров сантиметры см"),("length",".001","миллиметр миллиметра миллиметров миллиметры мм"),
    ("length",".0254","дюйм дюйма дюймов дюймы"),("length","1609.344","миля миль мили"),
    ("weight",1,"грамм грамма граммов граммы г"),("weight",1000,"килограмм килограмма килограммов килограммы кг"),
    ("volume",1,"литр литра литров литры л"),("volume",".001","миллилитр миллилитра миллилитров миллилитры мл")]:
    for alias in names.split():UNITS[alias]=(group,Decimal(scale),names.split()[0])

def calendar_day(text,today):
    if text=="нового года":return date(today.year+1,1,1)
    m=re.fullmatch(r"(\d{1,2}) ([а-я]+)(?: (\d{4})(?: года)?)?",text)
    if not m or m[2] not in MONTHS:return None
    years=[int(m[3])] if m[3] else range(today.year,today.year+9)
    for year in years:
        try:day=date(year, MONTHS.index(m[2])+1,int(m[1]))
        except ValueError:continue
        if m[3] or day>=today:return day
    return None

def money(cents):
    rub,kop=divmod(cents,100)
    return f"{rub} руб."+(f" {kop} коп." if kop else "")

def amount(x):
    return format(x.quantize(Decimal("0.000001"),rounding=ROUND_HALF_UP),"f").rstrip("0").rstrip(".").replace(".",",")

def everyday(s,now=None):
    now=now or datetime.now(ZONE)
    m=re.fullmatch(r"(?:сколько (?:сейчас )?времени|который (?:сейчас )?час|время) в (.+)",s)
    if m and m[1] in CITIES:
        local=now.astimezone(ZoneInfo(CITIES[m[1]]))
        return f"В {m[1].title()} сейчас {local:%H:%M}, {local:%d.%m}."
    n=numbers(s)
    n=re.sub(r"^переведи (полтора|полторы) ", "переведи 1.5 ", n)
    m=re.fullmatch(r"(сколько дней (?:осталось )?до|какой день недели(?: будет| был)?) (.+)",n)
    if m:
        day=calendar_day(m[2],now.date())
        if day is None:return "Уточни дату. Назови число и месяц."
        if m[1].startswith("какой"):return f"{day:%d.%m.%Y} — {WEEK[day.weekday()]}."
        diff=(day-now.date()).days
        return f"Осталось дней — {diff}." if diff>=0 else "Эта дата уже прошла."
    m=re.fullmatch(r"сколько (?:времени|часов) (?:с|от) (\d{1,2})(?: (\d{1,2}))? до (\d{1,2})(?: (\d{1,2}))?",n)
    if m:
        a,b,c,d=map(int,m.groups("0"))
        if max(a,c)>23 or max(b,d)>59:return "Уточни время."
        return fmt(((c-a)*3600+(d-b)*60)%86400)
    m=re.fullmatch(r"переведи (\d{1,9}(?:[.]5)?) ([а-я]+) в ([а-я]+)",n)
    if m and m[2] in UNITS and m[3] in UNITS:
        g,a,_=UNITS[m[2]]
        h,b,_=UNITS[m[3]]
        if g!=h:return "Эти единицы несовместимы."
        value=Decimal(m[1])*a/b
        if 0<value<Decimal("0.000001"):return "Результат меньше одной миллионной."
        return f"{m[3].capitalize()} — {amount(value)}."
    m=re.fullmatch(r"пересчитай (\d{1,8}) ([а-я]+) с (\d{1,4}) порци(?:й|и) на (\d{1,4})(?: порци(?:й|и|ю))?",n)
    if m:
        if not int(m[3]) or not int(m[4]):return "Число порций должно быть положительным."
        return f"Понадобится {amount(Decimal(m[1])*int(m[4])/int(m[3]))} {m[2]}."
    m=re.fullmatch(r"раздели счет (\d{1,9})(?: рубл(?:я|ей|ь))? на (\d{1,3}|двоих|троих|четверых|пятерых)(?: человек)?",n)
    if m:
        people=int(m[2]) if m[2].isdigit() else {"двоих":2,"троих":3,"четверых":4,"пятерых":5}[m[2]]
        if people<1:return "Уточни число человек."
        each,extra=divmod(int(m[1])*100,people)
        if not extra:return "С каждого по "+money(each)
        return f"По {money(each+1)} платят {extra} из {people}. Остальные по {money(each)}"
    m=re.fullmatch(r"(?:посчитай )?скидк[ау] (\d{1,3})(?: процент(?:ов|а)?)? от (\d{1,9})(?: рубл(?:я|ей|ь))?",n)
    if m:
        rate,price=map(int,m.groups())
        if rate>100:return "Скидка не может быть больше ста процентов."
        return f"Экономия {money(rate*price)} К оплате {money((100-rate)*price)}"
    return None
