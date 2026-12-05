"""The relay and the status LED."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ._kasa import Module
from .const import DOMAIN
from .coordinator import KasaConfigEntry, KasaCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KasaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the entities."""
    coordinator = entry.runtime_data
    entities: list[KasaEntity] = [KasaRelay(coordinator)]
    if Module.Led in coordinator.data.modules:
        entities.append(KasaLed(coordinator))
    async_add_entities(entities)


class KasaEntity(CoordinatorEntity[KasaCoordinator], SwitchEntity):
    """Common device details."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: KasaCoordinator, suffix: str = "") -> None:
        super().__init__(coordinator)
        device = coordinator.data
        unique = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{unique}{suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique)},
            manufacturer="TP-Link",
            model=device.model,
            name=coordinator.config_entry.title,
            sw_version=device.hw_info.get("sw_ver"),
            hw_version=device.hw_info.get("hw_ver"),
        )


class KasaRelay(KasaEntity):
    """The switch itself."""

    _attr_name = None

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.is_on

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        device = self.coordinator.data
        return {
            "protocol": device.config.connection_type.encryption_type.value,
            "firmware": device.hw_info.get("sw_ver"),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(lambda d: d.turn_on())

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(lambda d: d.turn_off())


class KasaLed(KasaEntity):
    """The status LED."""

    _attr_translation_key = "led"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: KasaCoordinator) -> None:
        super().__init__(coordinator, "_led")

    @property
    def available(self) -> bool:
        return super().available and Module.Led in self.coordinator.data.modules

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.modules[Module.Led].led

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(lambda d: d.modules[Module.Led].set_led(True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_command(lambda d: d.modules[Module.Led].set_led(False))
