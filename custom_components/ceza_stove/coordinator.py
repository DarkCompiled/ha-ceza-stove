"""Holds the latest stove values: pushed over MQTT, polled as a fallback."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import CezaAuthError, CezaClient, CezaError
from .const import CONF_MAC

_LOGGER = logging.getLogger(__name__)

type CezaConfigEntry = ConfigEntry[CezaCoordinator]


class CezaCoordinator(DataUpdateCoordinator[dict[str, str]]):
    def __init__(
        self, hass: HomeAssistant, entry: CezaConfigEntry, client: CezaClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Ceza stove",
            update_interval=timedelta(minutes=5),
        )
        self.client = client
        self.mac: str = entry.data[CONF_MAC]

    async def _async_update_data(self) -> dict[str, str]:
        try:
            statuses = await self.hass.async_add_executor_job(
                self.client.get_statuses, self.mac
            )
        except CezaAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CezaError as err:
            raise UpdateFailed(str(err)) from err
        return {**(self.data or {}), **statuses}

    @callback
    def async_merge(self, statuses: dict[str, str]) -> None:
        self.async_set_updated_data({**(self.data or {}), **statuses})

    async def async_command(self, code: str, value: str) -> None:
        try:
            await self.hass.async_add_executor_job(
                self.client.send_command, self.mac, code, value
            )
        except CezaError as err:
            raise HomeAssistantError(str(err)) from err
        # Show the new value now; the stove's next report will correct it.
        self.async_merge({code: value})
