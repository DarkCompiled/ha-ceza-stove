"""Shared entity base."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CezaCoordinator


class CezaEntity(CoordinatorEntity[CezaCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: CezaCoordinator, code: str, key: str) -> None:
        super().__init__(coordinator)
        self._code = code
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.mac}_{code}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.mac)},
            manufacturer="Ceza",
            name="Pellet stove",
        )

    @property
    def raw_value(self) -> str | None:
        return self.coordinator.data.get(self._code)

    @property
    def available(self) -> bool:
        return super().available and self.raw_value is not None

    def number_value(self) -> float | None:
        try:
            return float(self.raw_value)
        except (TypeError, ValueError):
            return None
