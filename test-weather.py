import sys,types
from datetime import datetime
from pathlib import Path
local=types.ModuleType("local")
local.__path__=["jarvis_code"]
sys.modules["local"]=local
from local.weather import format_forecast, Location, weather
from zoneinfo import ZoneInfo
import asyncio
ZONE=ZoneInfo('Europe/Moscow')
from local.tv import routes,normalize
now=datetime(2026,12,20,23,45,tzinfo=ZONE)
data=dict(current=dict(time="2026-12-20T23:45",temperature_2m=-18.4,apparent_temperature=-22.4,
                       weather_code=0,wind_speed_10m=.3,relative_humidity_2m=87),
          daily=dict(time=["2026-12-20","2026-12-21","2026-12-22"],temperature_2m_min=[-19,-23,-18],
                     temperature_2m_max=[-10,-18,-9],weather_code=[3,45,71],precipitation_probability_max=[0,0,28]))
for q,expected in [("погода","минус 18"),("погода завтра","туман"),("послезавтра","снег"),("на неделю","минус 23")]:
    assert expected in format_forecast(q,data,now,"Москва")
table=routes(Path("station-intents.yaml"))
for phrase in ("включи музыку","запусти Яндекс Музыку","открой музыку в Кинопоиске"):
    assert "kpatv://music/" in table[normalize(phrase)][1]["data"]["command"]
print("weather and music checks passed")

class Store:
    async def async_save(self,value):self.data=value
class Session:
    def get(self,url,params,**kwargs):
        self.params=params
        return self
    async def __aenter__(self):return self
    async def __aexit__(self,*args):pass
    def raise_for_status(self):pass
    async def json(self):
        if "name" in self.params:
            return dict(results=[dict(id=i,name="Город",admin1=region,latitude=50+i,longitude=40+i,timezone=tz)
                 for i,region,tz in [(1,"Запад","Europe/Moscow"),(2,"Восток","Asia/Omsk")]])
        dt=datetime.now(ZoneInfo(self.params["timezone"]))
        data["current"]["time"]=dt.isoformat(timespec="minutes")
        data["daily"]["time"][0]=dt.date().isoformat()
        return data

async def check():
    store=Store()
    location=Location(store)
    assert "Для какого города" in await weather("погода",None,location)
    sess=Session()
    options=await location.configure(sess,"find Город")
    assert len(options["choices"])==2 and location.city is None
    try:await location.configure(sess,"set 99")
    except ValueError:pass
    else:raise AssertionError("Invalid choice accepted")
    await location.configure(sess,"set 2")
    location=Location(store,store.data["city"])
    assert "Город" in await weather("погода",sess,location)
    assert sess.params["latitude"]==52 and sess.params["timezone"]=="Asia/Omsk"
    await location.configure(sess,"find Город")
    await location.configure(sess,"set 1")
    assert location.cache is None
    await weather("погода",sess,location)
    assert sess.params["latitude"]==51 and sess.params["timezone"]=="Europe/Moscow"
    await location.configure(sess,"clear")
    assert not store.data["city"] and location.cache is None
asyncio.run(check())
print("location setup, persistence, switch and reset passed")
