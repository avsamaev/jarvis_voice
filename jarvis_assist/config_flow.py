from homeassistant.config_entries import ConfigFlow

class JarvisFlow(ConfigFlow, domain="jarvis_assist"):
    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id("jarvis_assist")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Джарвис", data={})
