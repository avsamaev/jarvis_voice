from homeassistant.components import conversation
from homeassistant.helpers import intent
from homeassistant.exceptions import HomeAssistantError

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Jarvis()])

class Jarvis(conversation.ConversationEntity):
    _attr_name = "Jarvis ZAI"
    _attr_unique_id = "jarvis_assist_zai"
    @property
    def supported_languages(self):
        return ["ru"]
    async def _async_handle_message(self, user_input, chat_log):
        result = intent.IntentResponse(language=user_input.language)
        try:
            await self.hass.services.async_call("jarvis_code","ask",
                {"text":"Джарвис, " + user_input.text.strip()},blocking=True,context=user_input.context)
            result.async_set_speech("Ответ отправлен на телевизор.")
        except HomeAssistantError:
            result.async_set_speech("Не удалось передать ответ на телевизор.")
        return conversation.ConversationResult(response=result,conversation_id=user_input.conversation_id)
