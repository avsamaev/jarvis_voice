"""Offline regression tests for GitHub issues 1–20. No network or audio."""
import asyncio
import sys
import types
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo
from pathlib import Path

pkg=types.ModuleType("local")
pkg.__path__=["jarvis_code"]
sys.modules["local"]=pkg
for name in ("storage","event"):
    stub=types.ModuleType(name)
    stub.Store=object
    stub.async_track_time_interval=None
    sys.modules["homeassistant.helpers."+name]=stub
from local.home import Home
from local.clockwork import schedule, split_phrase, ZONE
from local.tv import normalize, routes
from local.weather import Location, weather
from local.everyday import everyday

table=routes(Path("station-intents.yaml"))
now=datetime(2026,12,31,23,30,tzinfo=ZONE)

class HomeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.home=Home.__new__(Home)
        self.home.stopwatch={}
        self.home.lock=asyncio.Lock()
        self.home.items=[]
        self.home.save=AsyncMock()
        self.services=AsyncMock()
        self.home.hass=types.SimpleNamespace(services=self.services)
        self.rows=[]
        self.services.async_call.return_value={"todo.shopping_list":{"items":self.rows}}

    async def ask(self,text):
        request,custom=split_phrase(text)
        phrase=normalize(request)
        self.assertNotIn(phrase,table)
        return await self.home.control(phrase,custom)

    async def test01_adjust(self):
        await self.ask("Таймер на десять минут и скажи пора")
        item=self.home.items[0]
        start=item["at"]
        await self.ask("Добавь к таймеру пять минут")
        self.assertEqual(item["at"],start+300)
        await self.ask("Сократи таймер на 2 минуты")
        await self.ask("Сократи таймер на 20 минут")
        self.assertEqual(item["at"],start+180)
        self.assertEqual(item["text"],"пора")
        self.assertEqual(self.home.save.await_count,3)
        await self.ask("Поставь таймер сна на час")
        self.assertEqual(self.home.items[-1]["kind"],"sleep")
        await self.ask("Отмени таймер сна")
        self.assertEqual(self.home.items,[item])

    async def test02_named(self):
        await self.ask("Поставь таймер паста на десять минут")
        await self.ask("Таймер чай на две минуты")
        self.assertIn("Уточни",await self.ask("Добавь к таймеру минуту"))
        self.assertIn("паста",await self.ask("Сколько осталось на таймере паста"))
        await self.ask("Продли таймер паста на минуту")
        await self.ask("Отмени таймер кофе")
        self.assertEqual(len(self.home.items),2)
        await self.ask("Отмени таймер паста")
        self.assertEqual(self.home.items[0]["name"],"чай")
        self.assertEqual(len(self.home.items),1)

    async def test03_wake(self):
        t=int(now.timestamp())
        rows=[dict(kind="alarm",at=t+n) for n in (9000,-1,1800)]
        self.assertIn("30 мин",schedule("сколько осталось до будильника",rows,t))
        self.assertIn("Нет",await self.ask("сколько до подъёма"))

    async def test04_laps(self):
        with patch("local.extras.time",types.SimpleNamespace(monotonic=iter([10,25,32]).__next__)):
            await self.ask("Запусти секундомер")
            self.assertIn("15 сек",await self.ask("Отметь круг"))
            self.assertIn("Круг 2. 7 сек",await self.ask("Отметь круг"))

    async def test05_check(self):
        self.rows.append(dict(summary="Молоко",uid="123"))
        self.assertIn("Есть",await self.ask("Есть ли молоко в списке покупок"))
        self.assertIn("нет",await self.ask("Есть ли молочный шоколад в списке покупок"))

    async def test06_complete(self):
        self.rows.append(dict(summary="Молоко",uid="123"))
        await self.ask("Отметь молоко как купленное")
        call=self.services.async_call.await_args
        self.assertEqual(call.args[1],"update_item")
        self.assertEqual(call.args[2]["item"],"123")
        self.assertEqual(call.args[2]["status"],"completed")
        self.rows.append(dict(summary="молоко",uid="456"))
        await self.ask("Отметь молоко как купленное")
        self.assertEqual(self.services.async_call.await_args.args[1],"get_items")

    async def test07_duplicate(self):
        self.rows.append(dict(summary="  МОЛОКО ",uid="123"))
        self.assertIn("Уже",await self.ask("Добавь молоко в список покупок"))
        self.assertEqual(self.services.async_call.await_count,1)
        await self.ask("Добавь хлеб в список покупок")
        self.assertEqual(self.services.async_call.await_args.args[1],"add_item")

    async def test08_cities(self):
        self.assertIn("03:30, 01.01",everyday("сколько времени в токио",now))
        self.assertIn("21:30",everyday("который час в москве",now))

    async def test09_countdown(self):
        self.assertIn("— 1.",everyday("сколько дней до 1 января",now))
        self.assertIn("— 425.",everyday("сколько дней до 29 февраля",now))

    async def test10_weekday(self):
        self.assertIn("воскресенье",await self.ask("Какой день недели 9 мая 2027 года"))
        self.assertIn("Уточни",await self.ask("Какой день недели 31 апреля"))

    async def test11_interval(self):
        self.assertEqual(await self.ask("Сколько времени с 22:30 до 7:15"),"8 ч. 45 мин.")
        self.assertIn("Уточни",await self.ask("Сколько времени с 24:10 до 6:00"))

    async def test12_units(self):
        for phrase,want in [("5 километров в метры","5000"),("полтора литра в мл","1500"),
                            ("3 кг в граммы","3000"),("200 мл в литры","0,2"),("5 кг в метры","несовместимы")]:
            value=await self.ask("Переведи "+phrase)
            self.assertIn(want,value)

    async def test13_recipe(self):
        self.assertIn("450",await self.ask("Пересчитай 300 граммов с 4 порций на 6"))
        self.assertIn("положительным",await self.ask("Пересчитай 300 граммов с 0 порций на 6"))

    async def test14_bill(self):
        ans=await self.ask("Раздели счёт 2500 на троих")
        self.assertIn("833 руб. 33 коп.",ans)
        self.assertIn("833 руб. 34 коп.",ans)
        self.assertIn("1 из 3",ans)
        self.assertIn("Уточни",await self.ask("Раздели счет 1200 на 0"))

    async def test15_discount(self):
        ans=await self.ask("Скидка 15 процентов от 2000")
        self.assertIn("300 руб.",ans)
        self.assertIn("1700 руб.",ans)

    async def forecast(self,phrase):
        import time
        loc=Location(None,{"name":"Омск","timezone":"Asia/Omsk"})
        today=datetime.now(ZoneInfo("Asia/Omsk")).date().isoformat()
        data=dict(time=[today,"next"],sunrise=[today+"T07:11",None],sunset=[None,"2027-01-02T18:35"],
                  daylight_duration=[36015,0],precipitation_probability_max=[10,70],
                  temperature_2m_max=[-6,-3],uv_index_max=[None,3.2])
        loc.cache=(time.monotonic(),dict(current={},daily=data))
        self.assertIsNone(await self.ask(phrase))
        return await weather(normalize(phrase),None,loc)

    async def test16_sun(self):
        self.assertIn("18:35",await self.forecast("Во сколько завтра закат"))
        self.assertIn("07:11",await self.forecast("Когда рассвет"))
        self.assertIn("нет времени",await self.forecast("Когда завтра восход"))

    async def test17_daylight(self):
        self.assertIn("10 ч. 0 мин",await self.forecast("Сколько длится световой день"))

    async def test18_umbrella(self):
        self.assertIn("70 процентов. Лучше",await self.forecast("Нужен ли завтра зонт"))
        self.assertIn("вряд",await self.forecast("Брать ли зонт"))

    async def test19_compare(self):
        self.assertIn("теплее. Разница в градусах — 3",await self.forecast("Завтра теплее чем сегодня"))

    async def test20_uv(self):
        self.assertIn("3,2",await self.forecast("Какой завтра УФ-индекс"))
        self.assertIn("Нет данных",await self.forecast("Какой УФ-индекс"))

if __name__=="__main__":
    unittest.main()
