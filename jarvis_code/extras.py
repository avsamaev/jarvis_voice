"""Small local skills. No free text is evaluated as a command."""
import random
import re
import time
from .clockwork import numbers,fmt

def tools(s,stopwatch):
    if s in ("подбрось монетку","орел или решка","брось монетку","подкинь монетку"):
        return random.choice(["Орёл","Решка"])
    if s in ("кинь кубик","брось кубик","подбрось кубик"):
        return "Выпало "+str(random.randint(1,6))
    if s in ("запусти секундомер","включи секундомер","засеки время"):
        stopwatch.clear()
        stopwatch["start"]=time.monotonic()
        return "Секундомер запущен."
    if s in ("отметь круг","засеки круг","новый круг","круг секундомера"):
        if "start" not in stopwatch:return "Секундомер не запущен."
        now=time.monotonic()
        elapsed=now-stopwatch.get("last",stopwatch["start"])
        stopwatch["last"]=now
        stopwatch["laps"]=stopwatch.get("laps",0)+1
        return f'Круг {stopwatch["laps"]}. '+fmt(elapsed)
    if s in ("останови секундомер","выключи секундомер","сколько прошло времени","сколько на секундомере","секундомер"):
        if "start" not in stopwatch:return "Секундомер не запущен."
        elapsed=time.monotonic()-stopwatch["start"]
        if s.startswith(("останови","выключи")):stopwatch.clear()
        return "Прошло "+fmt(elapsed)
    n=numbers(s)
    m=re.fullmatch(r"(?:(?:выбери|скажи|назови|загадай) )?(?:случайное )?число от (\d{1,8}) до (\d{1,8})",n)
    if m:
        lo,hi=sorted(map(int,m.groups()))
        return str(random.randint(lo,hi))
    m=re.fullmatch(r"(?:(?:сколько будет|посчитай|вычисли) )?(\d{1,9}) (плюс|минус|умножить на|умножь на|разделить на|поделить на|процентов от|процента от|процент от) (\d{1,9})",n)
    if m:
        a,b=int(m[1]),int(m[3])
        op=m[2]
        if op=="плюс":return str(a+b)
        if op=="минус":return str(a-b)
        if op.startswith("умнож"):return str(a*b)
        if op.startswith("процент"):return str(a*b/100).replace(".",",")
        return str(round(a/b,6)).replace(".",",") if b else "На ноль делить нельзя."
    if s in ("что ты умеешь","помощь","список команд","какие команды ты понимаешь"):
        return ("Скажи, например, поставь таймер на десять минут и скажи проверь духовку. "
                "Разбуди меня в семь утра. Включи новости. Поставь паузу. Добавь молоко в список покупок.")
    if re.match(r"^(закажи|купи|оплати|позвони|отправь сообщение|забронируй|арендуй|переведи деньги) ",s):
        return "Эта функция не подключена. Действие не выполнено."
    if re.match(r"^(включи|выключи|открой|закрой|поставь) (?:свет|лампу|кофеварку|чайник|замок|кондиционер|камеру|розетку|радио|песню|музыку|плейлист|аудиокнигу|блютуз)(?: |$)",s):
        return "Это устройство или сервис пока не подключены."
    return None
