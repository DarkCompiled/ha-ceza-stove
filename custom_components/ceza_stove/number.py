from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CezaConfigEntry
from .entity import CezaEntity

# code: (key, min, max). Check these against the limits on your stove.
SETPOINTS = {
    "E001": ("room_setpoint", 10, 30),
    "E200": ("water_setpoint", 40, 80),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CezaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        CezaSetpoint(entry.runtime_data, code, *spec)
        for code, spec in SETPOINTS.items()
    )


class CezaSetpoint(CezaEntity, NumberEntity):
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_step = 1

    def __init__(self, coordinator, code, key, minimum, maximum) -> None:
        super().__init__(coordinator, code, key)
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum

    @property
    def native_value(self) -> float | None:
        return self.number_value()

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_command(self._code, str(int(value)))
