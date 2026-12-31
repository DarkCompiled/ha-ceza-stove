"""Tests for decoding stove alarm readings without a Home Assistant runtime."""

import importlib.util
from pathlib import Path
import unittest

path = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "ceza_stove"
    / "alarm.py"
)
spec = importlib.util.spec_from_file_location("ceza_stove_alarm", path)
assert spec is not None and spec.loader is not None
alarm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(alarm)


class AlarmTests(unittest.TestCase):
    def test_clear_and_known_alarms(self):
        self.assertFalse(alarm.alarm_active("0"))
        self.assertEqual(alarm.alarm_description("0"), "no_alarm")
        for code, description in (
            ("1", "ignition_failure"),
            ("2", "flame_extinguished"),
            ("3", "pellet_hopper_overtemperature"),
            ("4", "smoke_overtemperature"),
            ("5", "smoke_pressure"),
            ("6", "combustion_airflow"),
            ("7", "door_open"),
            ("8", "smoke_extractor_failure"),
        ):
            with self.subTest(code=code):
                self.assertTrue(alarm.alarm_active(code))
                self.assertEqual(alarm.alarm_description(code), description)

    def test_unrecognized_alarm_is_still_active(self):
        for value in ("9", "18", "999"):
            with self.subTest(value=value):
                self.assertTrue(alarm.alarm_active(value))
                self.assertEqual(alarm.alarm_description(value), "other")

    def test_missing_and_invalid_values_are_unknown(self):
        for value in (None, "", "-1", "off", "1,2", "²"):
            with self.subTest(value=value[:10] if value else value):
                self.assertIsNone(alarm.alarm_active(value))
                self.assertIsNone(alarm.alarm_description(value))


if __name__ == "__main__":
    unittest.main()
