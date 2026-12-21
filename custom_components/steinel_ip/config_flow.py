"""Configure native STEINEL Home Assistant discovery."""
import re

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .device import address, fingerprint, request, settings

SECRET = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
PATH = "devicesettings/mqtt"


class SteinelFlow(config_entries.ConfigFlow, domain="steinel_ip"):
    """One explicit, certificate-pinned setup per sensor."""

    VERSION = 1

    async def async_step_zeroconf(self, discovery_info):
        if not discovery_info.hostname.lower().startswith("steinel-"):
            return self.async_abort(reason="unsupported")
        try:
            self.host = address(discovery_info.host)
        except ValueError:
            return self.async_abort(reason="unsupported")
        self.context["title_placeholders"] = {"host": self.host}
        if self._async_current_entries() and any(
            entry.data.get("host") == self.host for entry in self._async_current_entries()
        ):
            return self.async_abort(reason="already_configured")
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                self.host = address(user_input["host"])
                self.pin = await fingerprint(self.host)
            except (OSError, ValueError, TimeoutError):
                errors["base"] = "connect"
            else:
                return await self.async_step_pair()
        return self.async_show_form(
            step_id="user", errors=errors,
            data_schema=vol.Schema({vol.Required("host", default=getattr(self, "host", "")): str}),
        )

    async def async_step_pair(self, user_input=None):
        errors = {}
        if user_input is not None:
            if not user_input["confirm"]:
                errors["base"] = "confirm"
            elif not any(e.state is config_entries.ConfigEntryState.LOADED
                         for e in self.hass.config_entries.async_entries("mqtt")):
                errors["base"] = "mqtt"
            else:
                try:
                    return await self._apply(user_input)
                except PermissionError:
                    errors["base"] = "auth"
                except (OSError, aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError):
                    errors["base"] = "failed"
        return self.async_show_form(
            step_id="pair", errors=errors,
            description_placeholders={"host": self.host, "pin": self.pin},
            data_schema=vol.Schema({
                vol.Required("password"): SECRET,
                vol.Required("broker"): vol.All(str, vol.Length(min=1)),
                vol.Required("username"): vol.All(str, vol.Length(min=1)),
                vol.Required("mqtt_password"): SECRET,
                vol.Required("tls", default=True): bool,
                vol.Required("confirm", default=False): bool,
            }),
        )

    async def _apply(self, form):
        async def api(path, body=None):
            return await request(self.host, self.pin, form["password"], path, body)

        device = await api("device")
        mac = re.sub("[:-]", "", str(device["MacAddress"])).lower()
        if not re.fullmatch("[0-9a-f]{12}", mac):
            return self.async_abort(reason="unsupported")
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured()
        current = await api(PATH)
        desired = settings(form, mac)
        if not desired.keys() <= current.keys():
            return self.async_abort(reason="unsupported")
        if current["Enable"] or any(current.get(k) for k in (
            "BrokerHostname", "Username", "SetupTopic", "Topic", "ClientId"
        )):
            return self.async_abort(reason="existing")
        if (await api(PATH, desired)).get("err") != 0:
            raise ValueError
        saved = await api(PATH)
        if any(saved.get(k) != v for k, v in desired.items() if k != "Password"):
            raise ValueError
        return self.async_create_entry(
            title=f"STEINEL {mac[-6:]}", data={"host": self.host}
        )
