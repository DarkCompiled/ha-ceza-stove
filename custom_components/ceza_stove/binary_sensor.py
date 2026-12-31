from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alarm import alarm_active
from .coordinator import CezaConfigEntry
from .entity import CezaEntity

WARNINGS = {
    "D401": "door_open",
    "D402": "service",
    "D406": "water_pressure_warning",
    "D412": "room_sensor_failure",
    "D413": "water_sensor_failure",
    "D414": "airflow_failure",
    "D415": "low_pellets",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CezaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        CezaWarning(entry.runtime_data, code, key)
        for code, key in WARNINGS.items()
    )
    async_add_entities([CezaAlarm(entry.runtime_data)])


class CezaWarning(CezaEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return self.raw_value.lower() not in ("", "0", "false", "off")


class CezaAlarm(CezaEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "D012", "stove_alarm")
        self._attr_unique_id = f"{coordinator.mac}_D012_alarm"

    @property
    def is_on(self) -> bool | None:
        return alarm_active(self.raw_value)
