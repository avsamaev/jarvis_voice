import re
import yaml
from pathlib import Path

ENTITY = "media_player.android_tv"
STATUS = "Проверь телевизор"


def normalize(text):
    text = re.sub(r"(?<!\d)1\s*\+\s*1(?!\d)", "один плюс один", text)
    s = " ".join(re.findall(r"[а-яa-z0-9]+", text.lower().replace("ё","е")))
    s = re.sub(r"^(?:джарвис |jarvis |пожалуйста )+", "", s)
    s = re.sub(r" пожалуйста$", "", s)
    s = re.sub(r"\b(?:т в|ти ви|tv|телек)\b", "тв", s)
    s = re.sub(r"\b(?:кино ?по[ий]ск|кинопоискъ|kinopoisk)\b", "кинопоиск", s)
    s = re.sub(r"\b(?:ру туб|рутюб|ру тюб|rutube)\b", "рутуб", s)
    s = re.sub(r"\b(?:окo|око|okko)\b", "окко", s)
    s = re.sub(r"\bivi\b", "иви", s)
    s = re.sub(r"\b(?:в контакте|вконтакте|вк|в к|vk) ?(?:видео|video)\b", "вк видео", s)
    s = re.sub(r"\b(?:ютюб|ю туб|youtube)\b", "ютуб", s)
    if re.fullmatch(r"(?:от|о)?крой(?:те)? ?ки? на поиске?", s):
        return "открой кинопоиск"
    s=re.sub(r"^(включи|выключи)ть ",r"\1 ",s)
    s=re.sub(r"^включите? таник\b", "включи титаник",s)
    s=re.sub(r"\b(?:интерстейлер|интерстеллер|интерстелар|интер стеллар)\b","интерстеллар",s)
    s=re.sub(r"^(включи|поставь|запусти|покажи) пожалуйста ",r"\1 ",s)
    s=re.sub(r"^отменить ", "отмени ",s)
    s=re.sub(r"\b(?:побуднем|побудням|по буднем)\b","по будням",s)
    s=re.sub(r"^ноги прикольный фильм ", "найди прикольный фильм ",s)
    return re.sub(r" на (?:телевизоре|телеке|тв)$", "", s)


def routes(path=Path("/config/station-intents.yaml")):
    intents = yaml.safe_load(path.read_text())["intents"]
    table = {}
    def add(name,*aliases):
        item = intents[name]
        action = item.get("action")
        if action and action["action"] not in ("androidtv.adb_command","remote.send_command"):
            raise ValueError(name)
        for phrase in [name,*item.get("extra_phrases",[]),*aliases]:
            table[normalize(phrase)] = (name, action)

    add(STATUS,"Статус телевизора","Телевизор включен","ТВ включен","Статус ТВ")
    add("Включи телевизор","Разбуди телевизор","Разбуди ТВ","Включи экран")
    add("Выключи телевизор","Выключи экран","Погаси экран","Отключи телевизор","Отключи ТВ")
    add("Поставь телевизор на паузу","Пауза","Поставь паузу","На паузу","Останови видео","Останови фильм","Поставь фильм на паузу","Стоп","Хватит","Поставь на паузу","Поставь видео на паузу")
    add("Продолжи просмотр телевизора","Продолжи","Играй","Продолжай","Сними паузу","Продолжи фильм","Продолжи просмотр","Продолжи воспроизведение","Сними с паузы","Продолжи видео")
    for word in ("тише","громче"):
        add("Сделай телевизор по"+word, *(prefix+mod+word+suffix
            for prefix in ("","сделай ") for mod in ("","по")
            for suffix in (""," телевизор"," ТВ"," звук")))
    add("Найди Интерстеллар на Кинопоиске","Поищи Интерстеллар в Кинопоиске")
    for app in ("Кинопоиск","Рутуб","Окко","Иви","ВК Видео"):
        add("Открой "+app)
    # Short Russian requests can lose the first syllable or split «Кинопоиск».
    add("Открой Кинопоиск", "Кройки на поиске", "Кройки на поиск",
        "Окройте на поиск", "Откройте на поиск", "Открой кино поиск",
        "Откройте Кинопоиск", "Окрой Кинопоиск", "Крой Кинопоиск",
        "Открой Кинопоиске", "Открой ки на поиск", "Открой ки на поиске",
        "Открой Кинопоиск на телевизоре", "Запустите Кинопоиск",
        "Включите Кинопоиск", "Кинопоиск")
    import copy
    youtube = copy.deepcopy(intents["Открой Кинопоиск"]["action"])
    data = youtube["data"]
    data["command"] = data["command"].replace("pkg=ru.kinopoisk.tv","pkg=com.google.android.youtube.tv")
    assert "pkg=com.google.android.youtube.tv" in data["command"]
    for verb in ("открой","запусти","включи"):
        table[verb+" ютуб"] = ("Открой YouTube",youtube)
    night = Path(__file__).with_name("night.sh").read_text()
    for mode, phrases in (
        ("start", ("Включи ночные часы", "Покажи ночные часы", "Ночные часы", "Покажи часы")),
        ("stop", ("Выключи ночные часы", "Убери часы", "Выключи часы")),
    ):
        action = {"action": "androidtv.adb_command", "target": {"entity_id": ENTITY},
                  "data": {"command": "mode=" + mode + "\n" + night}}
        for phrase in phrases:
            table[normalize(phrase)] = (phrases[0], action)
    news_routes(table)
    return table

def news_routes(table):
    action = {"action":"androidtv.adb_command","target":{"entity_id":ENTITY},"data":{"command":"""
[ "$(getprop ro.product.model)" = MiTV-MSSP1 ] || exit 1
dir=/data/local/tmp/ha_mitv_panel
settings put global power_picture_off 1
if [ -f "$dir/unmute" ]; then
  if dumpsys audio | grep -A1 '^- STREAM_MUSIC:' | grep -q 'Muted: true'; then
    input keyevent KEYCODE_VOLUME_MUTE
  fi
  rm -f "$dir/unmute"
fi
rm -f "$dir/resume"
am start -a android.intent.action.VIEW -d 'kpatv://tv/?channel_id=4365afa2385763c6814465311443c9bc' -p ru.kinopoisk.tv
"""}}
    music=action["data"]["command"].replace("kpatv://tv/?channel_id=4365afa2385763c6814465311443c9bc","kpatv://music/")
    for verb in ("включи","запусти","поставь","открой","давай послушаем"):
        for name in ("музыку","яндекс музыку","музыку в кинопоиске","музыку на кинопоиске","яндекс музыка"):
            table[verb+" "+name]=("Яндекс Музыка",dict(action,data={"command":music}))
    for verb in ("выключи музыку","останови музыку","поставь музыку на паузу"):
        table[verb]=table["пауза"]
    for verb in ("продолжи музыку","продолжи воспроизведение музыки"):
        table[verb]=table["продолжи"]
    for verb in ("","включи ","включить ","покажи ","давай посмотрим ","открой ","поставь ","запусти "):
        for name in ("новости","рбк","р б к","канал рбк","новости рбк","телеканал рбк","новости на рбк","новости на кинопоиске"):
            table[verb+name]=("Новости РБК",action)
    # Public channel links from the Yandex TV guide, resolved locally on the TV.
    channels={
        "домашний":"4eb40c4c15b3f1288f4fb53b20557fe0",
        "карусель":"44bacd2c139817b0802741d0e7e1f755",
        "матч тв|матч":"49d78328c2da6e63b7f3a16c8626862c",
        "мир":"4c5507619976c5fba5afa33c04583f0b",
        "москва 24|москва двадцать четыре":"41982ecac610fe988f266cfde5ad5a08",
        "муз тв":"44a6c897f0765abfa9257926b9dddddd",
        "нтв|н т в":"4e9950d2d2407a1387a532bdef4b3ebd",
        "первый канал|первый|1 канал":"4aecd6b37658480180d30b43d03ce502",
        "россия 1|россия один":"49915b0d1520da79aa53f455c2cfa952",
        "спас":"41a0f81e79c523d4a8e280aacc8b0e16",
        "стс|с т с":"4984e085bc8e71ed8693d1071d5f5d3c",
        "тнт|т н т":"4d95ed1fcbde66eda02d5262102b4c4d",
        "тв 3|тв три":"4e4aa9676018adecb1dad8f3f8bda29f",
        "ю":"4274669121adb5ccac1580ec83324be8",
        "звезда":"4d1d6979385d28ebab8faae66cd97d72"}
    for names,channel in channels.items():
        cmd=action["data"]["command"].replace("4365afa2385763c6814465311443c9bc",channel)
        for verb in ("включи","переключи на","покажи","открой","запусти"):
            for name in names.split("|"):
                for noun in ("","канал ","телеканал "):
                    table[normalize(verb+" "+noun+name)]=(names.split("|")[0],dict(action,data={"command":cmd}))
