"""Tests for sensor setup with a minimal Home Assistant stub."""

import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "ceza_stove"


class SensorTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        names = (
            "homeassistant",
            "homeassistant.components",
            "homeassistant.components.sensor",
            "homeassistant.const",
            "homeassistant.core",
            "homeassistant.helpers",
            "homeassistant.helpers.entity_platform",
            "homeassistant.helpers.device_registry",
            "homeassistant.helpers.update_coordinator",
            "custom_components",
            "custom_components.ceza_stove",
            "custom_components.ceza_stove.coordinator",
        )
        modules = {name: types.ModuleType(name) for name in names}
        cls.modules_patch = patch.dict(sys.modules, modules)
        cls.modules_patch.start()
        cls.addClassCleanup(cls.modules_patch.stop)

        sensor = modules["homeassistant.components.sensor"]
        sensor.SensorDeviceClass = types.SimpleNamespace(
            TEMPERATURE="temperature",
            PRESSURE="pressure",
            DURATION="duration",
            VOLUME_FLOW_RATE="volume_flow_rate",
            ENUM="enum",
        )
        sensor.SensorEntity = type("SensorEntity", (), {})
        sensor.SensorStateClass = types.SimpleNamespace(MEASUREMENT="measurement")
        const = modules["homeassistant.const"]
        const.EntityCategory = types.SimpleNamespace(DIAGNOSTIC="diagnostic")
        const.UnitOfPressure = types.SimpleNamespace(BAR="bar")
        const.REVOLUTIONS_PER_MINUTE = "rpm"
        const.UnitOfTemperature = types.SimpleNamespace(CELSIUS="°C")
        const.UnitOfTime = types.SimpleNamespace(SECONDS="s")
        const.UnitOfVolumeFlowRate = types.SimpleNamespace(LITERS_PER_MINUTE="L/min")
        modules["homeassistant.core"].HomeAssistant = object
        modules["homeassistant.helpers.entity_platform"].AddConfigEntryEntitiesCallback = object
        modules["homeassistant.helpers.device_registry"].DeviceInfo = dict
        coordinator = modules["custom_components.ceza_stove.coordinator"]
        coordinator.CezaConfigEntry = object
        coordinator.CezaCoordinator = object

        class CoordinatorEntity:
            def __class_getitem__(cls, _item):
                return cls

            def __init__(self, coordinator):
                self.coordinator = coordinator

            @property
            def available(self):
                return True

        modules["homeassistant.helpers.update_coordinator"].CoordinatorEntity = CoordinatorEntity

        def load(name):
            qualified = f"custom_components.ceza_stove.{name}"
            spec = importlib.util.spec_from_file_location(qualified, COMPONENT / f"{name}.py")
            assert spec is not None and spec.loader is not None
            result = importlib.util.module_from_spec(spec)
            sys.modules[qualified] = result
            spec.loader.exec_module(result)
            return result

        load("const")
        load("alarm")
        load("entity")
        cls.sensor = load("sensor")

    async def asyncSetUp(self):
        self.coordinator = types.SimpleNamespace(
            mac="test",
            data={
                "D002": "290913_02",
                "D003": "670601_01",
                "D011": "30300005",
                "D150": "1.8",
                "D505": "264",
                "D506": "1901",
            },
        )
        entities = []
        await self.sensor.async_setup_entry(
            None,
            types.SimpleNamespace(runtime_data=self.coordinator),
            lambda new_entities: entities.extend(new_entities),
        )
        self.entities = {entity._attr_unique_id: entity for entity in entities}

    async def test_diagnostic_codes_preserve_text_and_availability(self):
        for code in ("D002", "D003", "D011"):
            with self.subTest(code=code):
                entity = self.entities[f"test_{code}"]
                self.assertEqual(entity.native_value, self.coordinator.data[code])
                self.assertEqual(entity._attr_entity_category, "diagnostic")
                self.assertTrue(entity.available)
        del self.coordinator.data["D003"]
        self.assertIsNone(self.entities["test_D003"].native_value)
        self.assertFalse(self.entities["test_D003"].available)

    async def test_numeric_measurements_and_updates(self):
        for code, expected, unit in (
            ("D150", 1.8, "s"),
            ("D505", 264.0, "L/min"),
            ("D506", 1901.0, "rpm"),
        ):
            with self.subTest(code=code):
                entity = self.entities[f"test_{code}"]
                self.assertEqual(entity.native_value, expected)
                self.assertEqual(entity._attr_native_unit_of_measurement, unit)
                self.assertEqual(entity._attr_state_class, "measurement")
        self.assertEqual(self.entities["test_D150"]._attr_device_class, "duration")
        self.assertEqual(
            self.entities["test_D505"]._attr_device_class, "volume_flow_rate"
        )
        self.assertEqual(
            self.entities["test_D505"]._attr_suggested_unit_of_measurement, "L/min"
        )
        self.coordinator.data["D150"] = "2.2"
        self.assertEqual(self.entities["test_D150"].native_value, 2.2)
        self.coordinator.data["D505"] = "invalid"
        self.assertIsNone(self.entities["test_D505"].native_value)

    async def test_stove_state_descriptions_and_raw_code(self):
        entity = self.entities["test_D009"]
        translations = json.loads(
            (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
        )["entity"]["sensor"]["state"]["state"]
        self.assertEqual(entity._attr_device_class, "enum")
        for code, state, label in (
            ("1", "off", "Off"),
            ("2", "activating", "Activating"),
            ("3", "on", "On"),
            ("4", "deactivating", "Deactivating"),
            ("5", "fault", "Fault"),
            ("6", "other", "Other state"),
            ("999", "other", "Other state"),
        ):
            with self.subTest(code=code):
                self.coordinator.data["D009"] = code
                self.assertEqual(entity.native_value, state)
                self.assertIn(state, entity._attr_options)
                self.assertEqual(translations[state], label)
                self.assertEqual(entity.extra_state_attributes["raw_code"], code)

        self.coordinator.data["D009"] = ""
        self.assertIsNone(entity.native_value)
        del self.coordinator.data["D009"]
        self.assertIsNone(entity.native_value)
        self.assertFalse(entity.available)

    async def test_new_entities_have_translations(self):
        translations = json.loads(
            (COMPONENT / "translations" / "en.json").read_text(encoding="utf-8")
        )["entity"]["sensor"]
        for code in ("D002", "D003", "D011", "D150", "D505", "D506"):
            with self.subTest(code=code):
                self.assertIn(self.entities[f"test_{code}"]._attr_translation_key, translations)


if __name__ == "__main__":
    unittest.main()
