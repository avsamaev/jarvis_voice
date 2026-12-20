import sys
sys.path.insert(0,"jarvis_code")
from clockwork import *
from tv import normalize
now=int(datetime(2026,12,20,23,20,tzinfo=ZONE).timestamp())
def run(q,items=None):
    if items is None:items=[]
    cmd,txt=split_phrase(q)
    result=schedule(normalize(cmd),items,now,txt)
    return result,items
for q,sec,phrase in [
 ("Поставь таймер на десять минут и скажи выключи духовку",600,"выключи духовку"),
 ("Таймер на полчаса с фразой проверь пирог",1800,"проверь пирог"),
 ("Поставь таймер на 1 минуту и 20 секунд",80,""),
 ("Поставь таймер на полтора часа",5400,""),
 ("Поставь будильник на 7:30 и скажи: Доброе утро!",29400,"Доброе утро!"),
 ("Разбуди меня завтра в семь утра со словами доброе утро",27600,"доброе утро"),
 ("Поставь будильник на семь тридцать по будням",29400,""),
 ("Выключи телевизор через час",3600,""),
 ("Напомни через пять минут позвонить маме",300,"позвонить маме"),
 ("Поставь таймер на 15 секунд и проверь чайник",15,"проверь чайник")]:
    result,items=run(q)
    assert items and items[0]["at"]==now+sec and items[0]["text"]==phrase,(q,result,items)
    assert not tick(items,now+sec-1)
    assert len(tick(items,now+sec))==1
    assert not tick(items,now+sec+1)
    if "будням" in q:assert len(items)==2 and items[-1]['at']==now+sec+86400
for q in ["как поставить будильник","не включай таймер","таймер на ноль секунд","будильник на 24:80","пауза","включи новости","поставь таймер","будильник на сегодня в 6 утра"]:
    assert not run(q)[1],q
_,a=run("Будильник на 8 утра")
run("отмени будильник",a)
assert not a
_,a=run("таймер на минуту")
tick(a,now+60)
schedule('отложи на пять минут',a,now+60)
assert a[0]['at']==now+360
tick(a,now+360)
schedule('стоп',a,now+360)
assert not a
print("clock checks passed")
import types
local=types.ModuleType("local")
local.__path__=["jarvis_code"]
sys.modules["local"]=local
from local.extras import tools
assert tools("сколько будет пять умножить на восемь",{})=="40"
assert run("Разбуди меня в 7 утра, побуднем!")[1][0]["days"]==list(range(5))
q,ls=run("Заведи будильник на 7.30 утра и скажи, пора вставать.")
assert ls[0]["text"]=="пора вставать" and ls[0]["at"]==now+29400
assert run("Поставь таймер на 10 минут с фразой «проверь духовку».")[1][0]["text"]=="проверь духовку"
run("Отменить будильник.",ls)
assert not ls
