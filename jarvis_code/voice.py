import asyncio
import time
import json
import os
import hashlib
from .tv import ENTITY, normalize
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from wyoming.client import AsyncTcpClient
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioStart, AudioChunk, AudioStop


async def recognize(data):
    fmt = dict(rate=16000,width=2,channels=1)
    async with AsyncTcpClient("whisper",10300) as client:
        await client.write_event(Transcribe(language="ru").event())
        await client.write_event(AudioStart(**fmt).event())
        for pos in range(0,len(data),4096):
            await client.write_event(AudioChunk(audio=data[pos:pos+4096],**fmt).event())
        await client.write_event(AudioStop().event())
        while (e := await client.read_event()) is not None:
            if Transcript.is_type(e.type):
                return Transcript.from_event(e).text.strip()
            if e.type == "error":
                break
    return ""


class Voice(HomeAssistantView):
    url = "/api/jarvis_voice"
    name = "api:jarvis_voice"
    requires_auth = False

    def __init__(self,hass,key,commands,home):
        self.home=home
        self.commands=commands
        self.hass = hass
        self.cipher = AESGCM(key)
        self.seen = {}
        self.busy = asyncio.Lock()

    async def duck(self,lower):
        try:
            async with asyncio.timeout(3):
                await self.hass.services.async_call("androidtv","adb_command",
                    {"entity_id":ENTITY,"command":"am start-foreground-service -n local.mitv.jarvis/.Duck --ez lower "+("true" if lower else "false")},blocking=True)
        except Exception:
            return False
        return True

    async def post(self,request):
        if not (request.remote or "").startswith(("192.168.1.","10.213.47.")):
            return web.Response(status=403)
        if not 37 <= (request.content_length or 0) <= 480036 or request.headers.get("Content-Encoding"):
            return web.Response(status=400)
        packet = await request.read()
        nonce = packet[:12]
        try:
            data = self.cipher.decrypt(nonce,packet[12:],None)
        except (InvalidTag,ValueError):
            return web.Response(status=403)
        now = time.time()
        self.seen = {k:v for k,v in self.seen.items() if now-v < 125}
        if abs(now-int.from_bytes(data[:8],"big"))>60 or nonce in self.seen:
            return web.Response(status=409)
        self.seen[nonce] = now
        if data[8:9]==b"G" and len(data)<512:
            try:
                result=await self.home.location.configure(async_get_clientsession(self.hass),data[9:].decode())
            except ValueError:
                return web.Response(status=400)
            except Exception:
                return web.Response(status=503)
            iv=os.urandom(12)
            body=json.dumps(result,ensure_ascii=False).encode()
            return web.Response(body=iv+self.cipher.encrypt(iv,body,b"geo"+nonce))
        if data[8:9]==b"S" and len(data)==25:
            def snapshot():
                msg=self.home.reply
                if msg and msg["until"]<time.time():
                    self.home.reply=msg=None
                return json.dumps({"jobs":[x for x in self.home.items if x["kind"]!="sleep"],"say":msg},ensure_ascii=False).encode()
            current=snapshot()
            if data[9:]==hashlib.sha256(current).digest()[:16]:
                try:
                    await asyncio.wait_for(self.home.changed.wait(),20)
                except asyncio.TimeoutError:
                    pass
                current=snapshot()
            iv=os.urandom(12)
            return web.Response(body=iv+self.cipher.encrypt(iv,current,b"schedule"+nonce))
        if data[8:9]==b"X" and len(data)==25:
            async with self.home.lock:
                for x in self.home.items[:]:
                    if x.get("ring") and x["id"].encode()==data[9:]:
                        self.home.items.remove(x)
                        await self.home.save()
            return web.Response(status=204)
        if data[8:] in (b"D",b"R"):
            ok=await self.duck(data[8:]==b"D")
            return web.Response(status=204 if ok else 503)
        if len(data)<3572:
            return web.Response(status=400)
        if self.busy.locked():
            return web.Response(status=429)
        async with self.busy:
            unmute=asyncio.create_task(self.duck(False))
            async with asyncio.timeout(35):
                text = await recognize(data[8:])
            await unmute
            if not text:
                return web.Response(status=422)
            await self.hass.services.async_call("jarvis_code","ask",{"text":"Джарвис, "+text},blocking=True)
        return web.Response(status=202 if normalize(text) in self.commands else 204)
