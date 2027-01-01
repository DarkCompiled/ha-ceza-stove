from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    REVOLUTIONS_PER_MINUTE,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .alarm import ALARM_DESCRIPTIONS, alarm_description
from .coordinator import CezaConfigEntry
from .entity import CezaEntity

TEMPERATURE = (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS)
PRESSURE = (SensorDeviceClass.PRESSURE, UnitOfPressure.BAR)
DURATION = (SensorDeviceClass.DURATION, UnitOfTime.SECONDS)
AIRFLOW = (SensorDeviceClass.VOLUME_FLOW_RATE, UnitOfVolumeFlowRate.LITERS_PER_MINUTE)
ROTATIONAL_SPEED = (None, REVOLUTIONS_PER_MINUTE)

DIAGNOSTICS = {
    "D002": "control_board_code",
    "D003": "security_code",
    "D011": "parameters_code",
}

STOVE_STATES = {
    "1": "off",
    "2": "activating",
    "3": "on",
    "4": "deactivating",
    "5": "fault",
}

# code: (key, (device class, unit) or None for text)
SENSORS = {
    "D012": ("alarms", None),
    "D150": ("pellet_feeder_duty_cycle", DURATION),
    "D505": ("airflow", AIRFLOW),
    "D506": ("smoke_extractor_speed", ROTATIONAL_SPEED),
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
    async_add_entities(
        CezaSensor(entry.runtime_data, code, key, None, diagnostic=True)
        for code, key in DIAGNOSTICS.items()
    )
    async_add_entities(
        [CezaStoveState(entry.runtime_data), CezaAlarmDescription(entry.runtime_data)]
    )


class CezaSensor(CezaEntity, SensorEntity):
    def __init__(self, coordinator, code, key, kind, *, diagnostic=False) -> None:
        super().__init__(coordinator, code, key)
        self._numeric = kind is not None
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if kind:
            self._attr_device_class, self._attr_native_unit_of_measurement = kind
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision = 0 if code == "D506" else 1
            if code == "D505":
                self._attr_suggested_unit_of_measurement = (
                    UnitOfVolumeFlowRate.LITERS_PER_MINUTE
                )

    @property
    def native_value(self):
        return self.number_value() if self._numeric else self.raw_value


class CezaStoveState(CezaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*STOVE_STATES.values(), "other"]

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "D009", "state")

    @property
    def native_value(self) -> str | None:
        value = self.raw_value
        return STOVE_STATES.get(value, "other") if value else None

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"raw_code": self.raw_value}


class CezaAlarmDescription(CezaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*ALARM_DESCRIPTIONS.values(), "other"]

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "D012", "alarm_description")
        self._attr_unique_id = f"{coordinator.mac}_D012_description"

    @property
    def native_value(self) -> str | None:
        return alarm_description(self.raw_value)
