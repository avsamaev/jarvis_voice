"""Weather and opt-in city selection. No GPS data or implicit location."""
import asyncio
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

URL="https://api.open-meteo.com/v1/forecast"
SEARCH="https://geocoding-api.open-meteo.com/v1/search"

class Location:
    def __init__(self,store,city=None):
        self.store=store
        self.city=city
        self.options={}
        self.cache=None

    async def configure(self,session,command):
        if command=="get":
            return {"current":self.city}
        if command.startswith("find "):
            name=command[5:].strip()
            if not 2<=len(name)<=90:raise ValueError()
            async with asyncio.timeout(8):
                async with session.get(SEARCH,params={"name":name,"language":"ru","count":10},allow_redirects=False) as r:
                    r.raise_for_status()
                    data=await r.json()
            choices={}
            for row in data.get("results",[]):
                try:
                    zone=ZoneInfo(row["timezone"])
                    label=", ".join(dict.fromkeys(x for x in (row["name"],row.get("admin2"),row.get("admin1"),row.get("country")) if x))
                    choices[str(row["id"])]=dict(id=str(row["id"]),name=row["name"],label=label,
                        latitude=float(row["latitude"]),longitude=float(row["longitude"]),timezone=zone.key)
                except (ValueError,TypeError,KeyError,ZoneInfoNotFoundError):
                    continue
            self.options=choices
            return {"choices":list(choices.values())}
        if command=="clear":city=None
        elif command.startswith("set ") and command[4:] in self.options:city=self.options[command[4:]]
        else:raise ValueError()
        await self.store.async_save({"city":city})
        self.city=city
        self.cache=None
        self.options={}
        return {"current":city}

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

def format_forecast(s,data,now,city):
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
        return f"{city}. За ближайшие семь дней от {temp(low)} до {temp(high)} градусов."
    if "завтра" in s:
        i=2 if "послезавтра" in s else 1
        return ("Послезавтра" if i==2 else "Завтра")+". "+city+". "+summary(day+i)
    if "сегодня" in s or "будет" in s or "осадк" in s:
        return city+". Сегодня "+summary(day)
    observed=datetime.fromisoformat(current["time"]).replace(tzinfo=now.tzinfo)
    if abs((now-observed).total_seconds())>3600:raise ValueError("stale")
    wind=str(current["wind_speed_10m"]).replace(".",",")
    return (f'{city}. Сейчас {sky(current["weather_code"])}, {temp(current["temperature_2m"])} градусов. '
            f'Ощущается как {temp(current["apparent_temperature"])}. Ветер {wind} метра в секунду. '
            f'Влажность {current["relative_humidity_2m"]} процентов.')

async def weather(s,session,location):
    city=location.city
    prompt="Для какого города нужен прогноз? В приложении Джарвис дома нажми Город для погоды и выбери населённый пункт."
    if s in ("какой у меня город","какой город выбран","город для погоды","смени город","измени город"):
        return (city["label"]+". " if city else "")+prompt
    if not re.search(r"\b(?:погод\w*|прогноз погоды|сколько градусов|какая температура|какой ветер|какая влажность|будет ли дождь|будет ли снег|будут ли осадки)\b",s):return None
    if s.startswith(("включи ","поставь ","напомни ","таймер ","разбуди ","открой ","что такое ","почему ")):return None
    if not city:return prompt
    name=city["name"]
    specified=re.search(r"\bв (?:городе )?([а-яa-z]+)",s)
    if specified and not specified[1].startswith(name.lower().replace("ё","е").rstrip("аяйь")[:5]):
        return "Выбран город "+city["label"]+". Изменить его можно в приложении Джарвис дома."
    try:
        zone=ZoneInfo(city["timezone"])
        if location.cache is None or time.monotonic()-location.cache[0]>=600:
            params={k:city[k] for k in ("latitude","longitude","timezone")}
            params.update(wind_speed_unit="ms",forecast_days=7,
                current="temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m",
                daily="weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max")
            async with asyncio.timeout(7):
                async with session.get(URL,params=params,allow_redirects=False) as response:
                    response.raise_for_status()
                    data=await response.json()
                    result=format_forecast(s,data,datetime.now(zone),name)
                    if location.city is city:location.cache=(time.monotonic(),data)
                    return result
        return format_forecast(s,location.cache[1],datetime.now(zone),name)
    except Exception:
        return "Не удалось получить свежий прогноз. Попробуй позже."
