"""Offline phrase routing checks. No TV, network, microphone or LLM calls."""
import itertools
from pathlib import Path
import sys
sys.path.insert(0,"jarvis_code")
from tv import normalize, routes
from films import movie_request

commands=routes(Path("station-intents.yaml"))
def classify(phrase):
    text=normalize(phrase)
    if text in commands and not commands[text][0].startswith("Найди Интерстеллар"):
        return "tv"
    return "film" if movie_request(text) else "other"

titles = """Титаник|Интерстеллар|Красотку|Матрицу|Начало|Дюну|Назад в будущее|Пятый элемент|Один дома|Форрест Гамп|Чужого|Крик|Маску|Остров проклятых|Брат 2|Иронию судьбы|Любовь и голуби|Служебный роман|День сурка|В джазе только девушки|1+1|Джентльмены|Паразиты|Тихое место|Крепкий орешек|ужастик|что-то романтическое|что-нибудь смешное|комедию|хоррор|мелодраму|фильм ужасов|триллер без крови|что-то доброе|лёгкое кино на вечер|мультик|детектив с неожиданной концовкой|семейную комедию|боевик|фантастику про космос|что-нибудь страшное|кино про любовь|романтическую комедию|что-то в духе Матрицы|старый советский фильм|приключения|фильм с Томом Хэнксом|что-то про путешествия во времени|что-нибудь интересное|кино""".split("|")
verbs=["включи","включите","поставь","запусти","давай посмотрим","давай глянем","хочу посмотреть","посмотрим","глянем","давайте посмотрим"]
prefix=["","Джарвис, ","Пожалуйста, ","Джарвис, пожалуйста, ","Jarvis! "]
mods=["","мне ","нам ","пожалуйста ","мне пожалуйста "]
ends=[""," на телевизоре"," на ТВ"," на телеке"," на Кинопоиске"," в Окко"," на Рутубе"," в ВК Видео"]
cases=set()
for v,p,m,t,e in itertools.product(verbs,prefix,mods,titles,ends):
    phrase=f"{p}{v} {m}{t}{e}"
    assert classify(phrase)=="film",phrase
    cases.add(phrase)
assert len(cases)==100000,len(cases)
for t,question in itertools.product(titles,["Не включай","Не надо включать","Не хочу смотреть","Не запускай","Как включить","Кто снял","Расскажи про","Что ты знаешь про","Почему не работает","Можно ли посмотреть"]):
    phrase=question+" "+t
    assert classify(phrase)=="other",phrase
    cases.add(phrase)
assert len(cases)==100500
print(len(cases),"unique phrases passed")
for phrase in ["включи свет","включи новости нет нет","включи телевизор и шея","включи ужастик ой не надо","поставь на паузу фильм","открой браузер","включи таймер","включи звук","включи песню Титаник","как включить кино"]:
    assert classify(phrase)=="other",phrase
for phrase in ["включи музыку","включи новости","Включи телевизор","Включи ВК Видео","включи кинопоиск","Поставь на паузу","включи Рутуб","включи Иви","включи Окко"]:
    assert classify(phrase)=="tv",phrase
assert normalize("Включите таник.")=="включи титаник"
assert normalize("Включи интерстейлер.")=="включи интерстеллар"
