import sys
sys.path.insert(0,"jarvis_code")
from tv import *
path=Path("station-intents.yaml")
t=routes(path)
n=0
for name,item in yaml.safe_load(path.read_text())["intents"].items():
    if name.startswith("Джарвис"):continue
    for phrase in [name,*item.get("extra_phrases",[])]:
        assert t[normalize(phrase)]==(name,item.get("action")),phrase
        n+=1
print(n,"station phrases")
for phrase,name in [("включи т. в.!","Включи телевизор"),("Выключи телек, пожалуйста","Выключи телевизор"),("Открой VK Видео на ТВ","Открой ВК Видео"),("Запусти YouTube","Открой YouTube"),("Пауза","Поставь телевизор на паузу"),("сделай тише","Сделай телевизор потише")]:
    assert t[normalize(phrase)][0]==name,phrase
for phrase in ["Не выключи ТВ","Как включить телевизор?","выключи телевизор и свет","Включи ТВ; reboot","Расскажи о кино"]:
    assert normalize(phrase) not in t
for phrase in ["Кройки на поиске","Окройте на поиск.","Откройте КиноПоиск","Кинопоиск"]:
    assert t[normalize(phrase)]==t["открой кинопоиск"]
for phrase in ["Что такое Кинопоиск?", "Не открывай Кинопоиск", "Как открыть Кинопоиск"]:
    assert normalize(phrase) not in t
assert t[normalize("Открой кинопойск")]==t["открой кинопоиск"]
assert t[normalize("Откройки на поиск")]==t["открой кинопоиск"]
from films import movie_request, rutube, launch
for phrase in ["Давай посмотрим романтическую комедию?", "Поищи Интерстеллар на Кинопоиске","Включи фильм Красотка","Хочу посмотреть кино"]:
    assert movie_request(normalize(phrase)),phrase
for phrase in ["Не включай фильм","Расскажи о фильме","открой кинопоиск","как включить телевизор"]:
    assert not movie_request(normalize(phrase))
item=dict(title="Красотка (1990)",duration=7177,id="a"*32)
assert rutube([item],"Красотка",1990,119)
for change in [dict(duration=96),dict(is_paid=True),dict(title="Красотка 1990 трейлер"),dict(id="bad;"),dict(title="Красотка 2018")]:
    assert not rutube([{**item,**change}],"Красотка",1990,119)
for phrase in ['новости','включи новости!','РБК','включить новости','Включи канал РБК']:
    assert 'channel_id=4365afa2385763c6814465311443c9bc' in t[normalize(phrase)][1]['data']['command']
for phrase in ['Путя новости, нет, нет, нет!', 'какие сегодня новости','не включай новости','телевизор']:
    assert normalize(phrase) not in t
assert movie_request(normalize('Ноги прикольный фильм на кинопоиске.'))
assert rutube([{**item,'id':'-233305174_456240523'}],"Красотка",1990,119,vk=True)[1]=='com.vk.tv'
