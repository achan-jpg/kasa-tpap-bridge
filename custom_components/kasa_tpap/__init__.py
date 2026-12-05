"""Kasa TPAP bridge: local control of TP-Link switches on old and new firmware."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import KasaConfigEntry, KasaCoordinator

PLATFORMS = [Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: KasaConfigEntry) -> bool:
    """Set up one switch."""
    coordinator = KasaCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KasaConfigEntry) -> bool:
    """Unload one switch."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
