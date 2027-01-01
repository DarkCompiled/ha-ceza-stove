"""Ceza pellet stove integration."""

from __future__ import annotations

from homeassistant.const import CONF_EMAIL, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant

from .api import CezaClient
from .const import CONF_DEVICE_ID, CONF_PASSWORD_MD5, CONF_VERIFY_SSL
from .coordinator import CezaConfigEntry, CezaCoordinator
from .listener import CezaListener

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_migrate_entry(hass: HomeAssistant, entry: CezaConfigEntry) -> bool:
    """Migrate older config entries to the current version."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        data = dict(entry.data)
        if CONF_USERNAME in data:
            username = data.pop(CONF_USERNAME)
            data.setdefault(CONF_EMAIL, username)
        hass.config_entries.async_update_entry(entry, data=data, version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: CezaConfigEntry) -> bool:
    client = CezaClient(
        entry.data[CONF_EMAIL],
        entry.data[CONF_PASSWORD_MD5],
        entry.data[CONF_DEVICE_ID],
    )
    coordinator = CezaCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    listener = CezaListener(
        client,
        coordinator.mac,
        entry.options.get(CONF_VERIFY_SSL, True),
        lambda statuses: hass.loop.call_soon_threadsafe(
            coordinator.async_merge, statuses
        ),
        lambda: hass.loop.call_soon_threadsafe(entry.async_start_reauth, hass),
    )
    listener.start()
    entry.async_on_unload(listener.stop)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CezaConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
