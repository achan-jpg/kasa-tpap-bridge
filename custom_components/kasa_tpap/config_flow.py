"""Setup, re-authentication and address changes."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from ._kasa import (
    Device,
    DeviceType,
    KasaException,
    UnsupportedDeviceError,
)
from .connection import LoginRefused, async_connect, config_to_save
from .const import CONF_DEVICE_CONFIG, DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class KasaTpapConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow for the bridge."""

    VERSION = 1

    async def _try(
        self, data: Mapping[str, Any], errors: dict[str, str]
    ) -> tuple[Device, dict[str, Any]] | None:
        host = data[CONF_HOST].strip()
        username = data[CONF_USERNAME].strip()
        try:
            device = await async_connect(host, username, data[CONF_PASSWORD])
        except LoginRefused as err:
            _LOGGER.error("Login failed: %s", err)
            errors["base"] = err.reason
        except UnsupportedDeviceError as err:
            _LOGGER.error("Unsupported device: %s", err)
            errors["base"] = "unsupported"
        except (KasaException, OSError) as err:
            _LOGGER.error("Cannot connect: %s", err)
            errors["base"] = "cannot_connect"
        else:
            try:
                if device.device_type not in (DeviceType.Plug, DeviceType.WallSwitch):
                    errors["base"] = "unsupported"
                    return None
                return device, {
                    CONF_HOST: host,
                    CONF_USERNAME: username,
                    CONF_PASSWORD: data[CONF_PASSWORD],
                    CONF_DEVICE_CONFIG: config_to_save(device),
                }
            finally:
                await device.disconnect()
        return None

    @staticmethod
    def _schema(defaults: Mapping[str, Any], *keys: str) -> vol.Schema:
        fields: dict[Any, Any] = {}
        for key in keys:
            if key == CONF_PASSWORD:
                fields[vol.Required(key)] = PASSWORD
            else:
                fields[vol.Required(key, default=defaults.get(key, vol.UNDEFINED))] = str
        return vol.Schema(fields)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input and (result := await self._try(user_input, errors)):
            device, data = result
            await self.async_set_unique_id(format_mac(device.mac))
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=device.alias or device.model, data=data)
        return self.async_show_form(
            step_id="user",
            data_schema=self._schema(
                user_input or {}, CONF_HOST, CONF_USERNAME, CONF_PASSWORD
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._update_step(
            "reauth_confirm",
            self._get_reauth_entry(),
            user_input,
            CONF_USERNAME,
            CONF_PASSWORD,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._update_step(
            "reconfigure",
            self._get_reconfigure_entry(),
            user_input,
            CONF_HOST,
            CONF_USERNAME,
            CONF_PASSWORD,
        )

    async def _update_step(self, step_id, entry, user_input, *keys) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input and (
            result := await self._try({**entry.data, **user_input}, errors)
        ):
            device, data = result
            await self.async_set_unique_id(format_mac(device.mac))
            self._abort_if_unique_id_mismatch(reason="wrong_device")
            return self.async_update_reload_and_abort(entry, data_updates=data)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self._schema(user_input or entry.data, *keys),
            errors=errors,
            description_placeholders={"host": entry.data[CONF_HOST]},
        )
