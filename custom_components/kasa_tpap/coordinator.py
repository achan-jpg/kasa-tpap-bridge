"""Polling and commands for one switch."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ._kasa import Device, KasaException
from .connection import LoginRefused, async_connect, config_to_save, refusal
from .const import CONF_DEVICE_CONFIG, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type KasaConfigEntry = ConfigEntry[KasaCoordinator]


class KasaCoordinator(DataUpdateCoordinator[Device]):
    """Own the device connection."""

    config_entry: KasaConfigEntry

    def __init__(self, hass: HomeAssistant, entry: KasaConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_HOST]}",
            update_interval=SCAN_INTERVAL,
        )
        self.device: Device | None = None
        self._lock = asyncio.Lock()
        self._refused: LoginRefused | None = None

    def _stop(self, refused: LoginRefused) -> ConfigEntryAuthFailed:
        """Block further login attempts until the user re-authenticates."""
        self._refused = refused
        _LOGGER.error("Login stopped (%s): %s", refused.reason, refused)
        return ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key=refused.reason
        )

    async def _drop(self) -> None:
        if self.device is not None:
            device, self.device = self.device, None
            await device.disconnect()

    async def _async_update_data(self) -> Device:
        async with self._lock:
            if self._refused:
                raise ConfigEntryAuthFailed(
                    translation_domain=DOMAIN, translation_key=self._refused.reason
                )
            try:
                if self.device is None:
                    data = self.config_entry.data
                    self.device = await async_connect(
                        data[CONF_HOST],
                        data[CONF_USERNAME],
                        data[CONF_PASSWORD],
                        data.get(CONF_DEVICE_CONFIG),
                    )
                    saved = config_to_save(self.device)
                    if saved != data.get(CONF_DEVICE_CONFIG):
                        self.hass.config_entries.async_update_entry(
                            self.config_entry,
                            data={**data, CONF_DEVICE_CONFIG: saved},
                        )
                else:
                    await self.device.update()
            except LoginRefused as err:
                await self._drop()
                raise self._stop(err) from err
            except KasaException as err:
                refused = refusal(err, self.device)
                # Reconnect from scratch next time, in case the firmware changed.
                await self._drop()
                if refused:
                    raise self._stop(refused) from err
                raise UpdateFailed(str(err)) from err
            return self.device

    async def async_command(self, command: Callable[[Device], Awaitable[object]]) -> None:
        """Run a command, then refresh the state."""
        async with self._lock:
            if self.device is None or self._refused:
                raise HomeAssistantError("The switch is not connected")
            try:
                await command(self.device)
            except KasaException as err:
                if refused := refusal(err, self.device):
                    await self._drop()
                    self._stop(refused)
                    self.config_entry.async_start_reauth(self.hass)
                raise HomeAssistantError(f"Command failed: {err}") from err
            finally:
                self.hass.async_create_task(self.async_request_refresh())

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        async with self._lock:
            await self._drop()
