import asyncio
import base64
import secrets
import logging
import re
import time
from datetime import timedelta
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval
from .clockwork import schedule,tick,LABEL,numbers,duration
from .tv import ENTITY
from .extras import tools
from .weather import Location

KEYS={"домой":"HOME","на главный экран":"HOME","главный экран":"HOME","назад":"BACK","вернись назад":"BACK",
      "вперед":"MEDIA_FAST_FORWARD","дальше":"MEDIA_NEXT","следующий":"MEDIA_NEXT","следующая серия":"MEDIA_NEXT",
      "следующий трек":"MEDIA_NEXT","предыдущая серия":"MEDIA_PREVIOUS","предыдущий трек":"MEDIA_PREVIOUS",
      "вверх":"DPAD_UP","выше":"DPAD_UP","вниз":"DPAD_DOWN","ниже":"DPAD_DOWN","вправо":"DPAD_RIGHT",
      "влево":"DPAD_LEFT","перемотай назад":"MEDIA_REWIND","перемотай вперед":"MEDIA_FAST_FORWARD"}

async def adb(hass,cmd):
    result=await hass.services.async_call("androidtv","adb_command",
            {"entity_id":ENTITY,"command":cmd},blocking=True,return_response=True)
    return ((result or {}).get(ENTITY) or {}).get("adb_response") or ""

async def speak(hass,text):
    encoded=base64.b64encode(text[:600].encode()).decode()
    await adb(hass,"am start-foreground-service -n local.mitv.jarvis/.Speak --es b64 "+encoded)

class Home:
    def __init__(self,hass,commands):
        self.hass=hass
        self.stopwatch={}
        self.reply=None
        self.commands=commands
        self.store=Store(hass,1,"jarvis_clock")
        self.lock=asyncio.Lock()
        self.changed=asyncio.Event()

    async def tv_audible(self):
        try:
            output=await asyncio.wait_for(adb(self.hass,"settings get global power_picture_off; dumpsys audio | grep -A4 '^- STREAM_MUSIC:'; dumpsys power | grep 'mWakefulness=' | head -1"),3)
            return (output.startswith("1") and "Muted: false" in output and
                    "(speaker): 0," not in output and "mWakefulness=Awake" in output)
        except Exception:
            return False

    async def answer(self,text):
        if await self.tv_audible():
            try:
                await speak(self.hass,text)
                return
            except Exception:
                pass
        self.reply=dict(id=secrets.token_hex(8),until=int(time.time())+20,text=text[:650])
        self.changed.set()
        self.changed=asyncio.Event()

    async def start(self):
        geo=Store(self.hass,1,"jarvis_location")
        self.location=Location(geo,(await geo.async_load() or {}).get("city"))
        self.items=(await self.store.async_load() or {}).get("items",[])
        async_track_time_interval(self.hass,self.check,timedelta(seconds=1))
        await self.check(None)

    async def save(self):
        await self.store.async_save({"items":self.items})
        self.changed.set()
        self.changed=asyncio.Event()

    async def check(self,_):
        now=int(time.time())
        if not any(x.get("ring",x["at"])<=now for x in self.items):return
        async with self.lock:
            fired=tick(self.items,now)
            await self.save()
        for x in fired:
            try:
                if x["kind"]=="sleep":
                    await adb(self.hass,self.commands["выключи телевизор"][1]["data"]["command"])
                else:
                    tv=await self.tv_audible()
                    if tv:
                        await speak(self.hass,x.get("text") or ("Пора вставать." if x["kind"]=="alarm" else "Время вышло."))
                    async with self.lock:
                        for item in self.items:
                            if item["id"]==x["id"] and item.get("ring"):
                                item["phone"]=not tv
                                await self.save()
                                break
            except Exception:
                logging.getLogger(__name__).warning("TV unavailable for %s",x["kind"])

    async def control(self,s,phrase=""):
        extra=tools(s,self.stopwatch)
        if extra is not None:return extra
        async with self.lock:
            old=repr(self.items)
            answer=schedule(s,self.items,int(time.time()),phrase)
            if old!=repr(self.items):await self.save()
        if answer:return answer
        if s in KEYS:
            await adb(self.hass,"input keyevent KEYCODE_"+KEYS[s])
            return ""
        if s in ("выключи звук","убери звук","без звука","отключи звук","включи звук","верни звук"):
            state="true" if s in ("включи звук","верни звук") else "false"
            await adb(self.hass,"if dumpsys audio | grep -A1 '^- STREAM_MUSIC:' | grep -q 'Muted: "+state+"'; then input keyevent KEYCODE_VOLUME_MUTE; fi")
            return ""
        m=re.fullmatch(r"(?:(?:поставь|сделай|установи|выстави) )?(?:звук|громкость)(?: телевизора)? (?:на )?(\d{1,3})(?: процент(?:ов|а)?)?",numbers(s))
        if m:
            level=int(m[1])
            if level>100:return "Громкость задаётся от нуля до ста."
            await adb(self.hass,"media volume --stream 3 --set "+str(level))
            return ""
        if s in ("какая громкость","какая сейчас громкость","сколько громкость"):
            out=await adb(self.hass,"media volume --stream 3 --get")
            value=re.search(r"volume is (\d+)",out)
            return "Громкость "+value[1] if value else "Не удалось узнать громкость."
        if s in ("что сейчас играет","что сейчас идет","что сейчас играет на телевизоре","что я смотрю"):
            out=await adb(self.hass,"dumpsys media_session | grep -A3 'PlaybackState {state=3,' | grep 'description=' | head -1")
            name=out.partition("description=")[2].split(",")[0].strip()
            return name if name and name!="null" else "Плеер не передал название."
        m=re.fullmatch(r"(?:добавь|запиши) (?:в список покупок (.+)|(.+) в список покупок)",s)
        if m:
            await self.hass.services.async_call("todo","add_item",{"entity_id":"todo.shopping_list","item":m[1] or m[2]},blocking=True)
            return "Добавлено в список покупок."
        if s in ("что купить","список покупок","что в списке покупок","прочитай список покупок"):
            result=await self.hass.services.async_call("todo","get_items",{"entity_id":"todo.shopping_list","status":["needs_action"]},blocking=True,return_response=True)
            return ", ".join(x["summary"] for x in result["todo.shopping_list"]["items"][:20]) or "Список покупок пуст."
        return None
