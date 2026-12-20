import sys,types
from datetime import datetime
from pathlib import Path
local=types.ModuleType("local")
local.__path__=["jarvis_code"]
sys.modules["local"]=local
from local.weather import format_forecast,ZONE
from local.tv import routes,normalize
now=datetime(2026,12,20,23,45,tzinfo=ZONE)
data=dict(current=dict(time="2026-12-20T23:45",temperature_2m=-18.4,apparent_temperature=-22.4,
                       weather_code=0,wind_speed_10m=.3,relative_humidity_2m=87),
          daily=dict(time=["2026-12-20","2026-12-21","2026-12-22"],temperature_2m_min=[-19,-23,-18],
                     temperature_2m_max=[-10,-18,-9],weather_code=[3,45,71],precipitation_probability_max=[0,0,28]))
for q,expected in [("погода","минус 18"),("погода завтра","туман"),("послезавтра","снег"),("на неделю","минус 23")]:
    assert expected in format_forecast(q,data,now)
table=routes(Path("station-intents.yaml"))
for phrase in ("включи музыку","запусти Яндекс Музыку","открой музыку в Кинопоиске"):
    assert "kpatv://music/" in table[normalize(phrase)][1]["data"]["command"]
print("weather and music checks passed")
