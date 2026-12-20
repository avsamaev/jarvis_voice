"""Open-Meteo forecast for Chaykovsky. Send only fixed city coordinates."""
import asyncio
import re
import time
from datetime import datetime
from .clockwork import ZONE

URL="https://api.open-meteo.com/v1/forecast?latitude=56.778079&longitude=54.148807&timezone=Asia%2FYekaterinburg&wind_speed_unit=ms&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m&daily=weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max&forecast_days=7"
_cache=None
_updated=0

def sky(code):
    if code in range(4):return ["ясно","малооблачно","переменная облачность","пасмурно"][code]
    if code in (45,48):return "туман"
    if code in (51,53,55):return "морось"
    if code in (56,57,66,67):return "ледяные осадки"
    if code in (61,63,65,80,81,82):return "дождь"
    if code in (71,73,75,77,85,86):return "снег"
    if code in (95,96,99):return "гроза"
    return "облачность и осадки уточняются"

def temp(value):
    v=round(value)
    return ("минус " if v<0 else "")+str(abs(v))

def format_forecast(s,data,now):
    current=data["current"]
    daily=data["daily"]
    day=daily["time"].index(now.date().isoformat())
    def summary(i):
        lo=temp(daily["temperature_2m_min"][i])
        hi=temp(daily["temperature_2m_max"][i])
        prob=daily["precipitation_probability_max"][i]
        return f'{sky(daily["weather_code"][i])}, от {lo} до {hi} градусов. Вероятность осадков {prob} процентов.'
    if "недел" in s:
        days=range(day,len(daily["time"]))
        low=min(daily["temperature_2m_min"][i] for i in days)
        high=max(daily["temperature_2m_max"][i] for i in days)
        return f"В Чайковском за ближайшие семь дней от {temp(low)} до {temp(high)} градусов."
    if "завтра" in s:
        i=2 if "послезавтра" in s else 1
        return ("Послезавтра" if i==2 else "Завтра")+" в Чайковском "+summary(day+i)
    if "сегодня" in s or "будет" in s or "осадк" in s:
        return "Сегодня в Чайковском "+summary(day)
    observed=datetime.fromisoformat(current["time"]).replace(tzinfo=ZONE)
    if abs((now-observed).total_seconds())>3600:raise ValueError("stale")
    wind=str(current["wind_speed_10m"]).replace(".",",")
    return (f'В Чайковском {sky(current["weather_code"])}, {temp(current["temperature_2m"])} градусов. '
            f'Ощущается как {temp(current["apparent_temperature"])}. Ветер {wind} метра в секунду. '
            f'Влажность {current["relative_humidity_2m"]} процентов.')

async def weather(s,session):
    global _cache,_updated
    if not re.search(r"\b(?:погод\w*|прогноз погоды|сколько градусов|какая температура|какой ветер|какая влажность|будет ли дождь|будет ли снег|будут ли осадки)\b",s):return None
    if s.startswith(("включи ","поставь ","напомни ","таймер ","разбуди ","открой ","что такое ","почему ")):return None
    if re.search(r"\bв (?!чайковском\b|городе чайковском\b)\w+",s):return "Пока я знаю погоду только в Чайковском Пермского края."
    try:
        if _cache is None or time.monotonic()-_updated>=600:
            async with asyncio.timeout(7):
                async with session.get(URL,allow_redirects=False) as response:
                    response.raise_for_status()
                    data=await response.json()
                    result=format_forecast(s,data,datetime.now(ZONE))
                    _cache,_updated=data,time.monotonic()
                    return result
        return format_forecast(s,_cache,datetime.now(ZONE))
    except Exception:
        return "Не удалось получить свежий прогноз для Чайковского."
