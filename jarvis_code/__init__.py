import base64
from .clockwork import split_phrase
from .home import Home
from .weather import weather
from .films import choose, launch, movie_request
import logging
from .tv import routes, normalize, STATUS, ENTITY
import asyncio
import re
from pathlib import Path
import voluptuous as vol
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.exceptions import HomeAssistantError

async def async_setup(hass, config):
    key = (await hass.async_add_executor_job(Path('/config/.jarvis-zai').read_text)).strip()
    busy = asyncio.Lock()
    commands = await hass.async_add_executor_job(routes)

    home=Home(hass,commands)
    await home.start()

    async def ask(call):
        if busy.locked():
            raise HomeAssistantError("Ещё обрабатываю предыдущий запрос")
        async with busy:
            match = re.fullmatch(r'(?:алиса[ ,]+)?(?:джарвис|код)[ ,:]+(.+)', call.data["text"].strip(), re.I)
            if not match or not match[1].strip():
                raise HomeAssistantError("Начните с «Джарвис» и задайте вопрос")
            request,custom=split_phrase(match[1])
            phrase=normalize(request)
            local=None
            if phrase not in commands or phrase in ("стоп","хватит"):
                local=await home.control(phrase,custom)
                if local is None:
                    local=await weather(phrase,async_get_clientsession(hass),home.location)
            if local is not None:
                if local:
                    try:
                        await home.answer(local)
                    except Exception:
                        logging.getLogger(__name__).warning("TV confirmation unavailable")
                return
            route = commands.get(phrase)
            if route and route[0].startswith("Найди Интерстеллар"):
                route = None
            film_command = None
            if route:
                name, action = route
                if name != STATUS:
                    domain, service = action["action"].split(".")
                    payload = {**action["target"], **action["data"]}
                    adb = domain == "androidtv"
                    response = await hass.services.async_call(domain,service,payload,
                        blocking=True,return_response=adb)
                    if adb:
                        output = ((response or {}).get(ENTITY) or {}).get("adb_response") or ""
                        if "Error" in output or "Exception" in output:
                            raise HomeAssistantError("ТВ отклонил команду")
                    logging.getLogger(__name__).info("Команда ТВ выполнена: %s",name)
                    return
                response = await hass.services.async_call("androidtv","adb_command",
                    {"entity_id":ENTITY,"command":"settings get global power_picture_off"},
                    blocking=True,return_response=True)
                state = str(((response or {}).get(ENTITY) or {}).get("adb_response","")).strip()
                answer = {"1":"Телевизор включён.","0":"Экран выключен."}.get(state,"Телевизор в сети.")
            elif movie_request(normalize(match[1])):
                try:
                    film = await choose(async_get_clientsession(hass),key,normalize(match[1]))
                except Exception:
                    film = None
                if film:
                    title,(service,package,url),prefer=film
                    if package:
                        film_command=launch(package,url)
                        answer=f"Открываю {title}. Сервис — {service}."
                    else:
                        answer=f"В каталоге есть ссылка на {title} в Окко, но открыть карточку на телевизоре не удалось."
                    if prefer and prefer!=service:
                        answer=f"На {prefer} не удалось подтвердить доступность. "+answer
                else:
                    answer="Не нашёл подтверждённую ссылку на фильм. Попробуй уточнить название и год."
            else:
                body = {"model":"glm-5.3-flash","thinking":{"type":"disabled"},"max_tokens":160,
                        "messages":[{"role":"system","content":"Ответь кратко по-русски для озвучивания, максимум два предложения, без разметки."},
                                    {"role":"user","content":match[1].strip()}]}
                try:
                    async with asyncio.timeout(18):
                        async with async_get_clientsession(hass).post(
                            'https://api.z.ai/api/paas/v4/chat/completions',
                            headers={'Authorization':'Bearer '+key},json=body,allow_redirects=False
                        ) as r:
                            r.raise_for_status()
                            answer = (await r.json())["choices"][0]["message"]["content"].strip()
                            if not answer:
                                raise ValueError()
                except Exception:
                    answer="Сейчас не удалось получить ответ."
            await home.answer(answer)
            entity=ENTITY
            if film_command:
                await asyncio.sleep(min(10,2+len(answer)/12))
                await hass.services.async_call("androidtv","adb_command",
                    {"entity_id":entity,"command":film_command},blocking=True)
    hass.services.async_register('jarvis_code','ask',ask,schema=vol.Schema(
        {vol.Required('text'):vol.All(str,vol.Length(min=5,max=1200))}))
    path = Path("/config/.jarvis-voice")
    if await hass.async_add_executor_job(path.is_file):
        from .voice import Voice
        hass.http.register_view(Voice(hass,base64.b64decode(await hass.async_add_executor_job(path.read_bytes)),commands,home))
    return True
