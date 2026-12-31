from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CezaConfigEntry
from .entity import CezaEntity

SWITCHES = {"F000": "power", "F001": "auto_on_off"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CezaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        CezaSwitch(entry.runtime_data, code, key) for code, key in SWITCHES.items()
    )


class CezaSwitch(CezaEntity, SwitchEntity):
    @property
    def is_on(self) -> bool:
        return self.raw_value.lower() not in ("", "0", "false", "off")

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_command(self._code, "1")

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_command(self._code, "0")
