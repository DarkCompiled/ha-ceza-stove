from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfPressure, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CezaConfigEntry
from .entity import CezaEntity

TEMPERATURE = (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS)
PRESSURE = (SensorDeviceClass.PRESSURE, UnitOfPressure.BAR)

# code: (key, (device class, unit) or None for text)
SENSORS = {
    "D009": ("state", None),
    "D012": ("alarms", None),
    "D507": ("smoke_temperature", TEMPERATURE),
    "D508": ("room_temperature", TEMPERATURE),
    "D509": ("water_temperature", TEMPERATURE),
    "D511": ("water_pressure", PRESSURE),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CezaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        CezaSensor(entry.runtime_data, code, key, kind)
        for code, (key, kind) in SENSORS.items()
    )


class CezaSensor(CezaEntity, SensorEntity):
    def __init__(self, coordinator, code, key, kind) -> None:
        super().__init__(coordinator, code, key)
        self._numeric = kind is not None
        if kind:
            self._attr_device_class, self._attr_native_unit_of_measurement = kind
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        return self.number_value() if self._numeric else self.raw_value
