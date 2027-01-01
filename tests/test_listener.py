"""Tests for routing MQTT updates to the configured stove."""

from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "ceza_stove"


class ListenerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = (
            "paho",
            "paho.mqtt",
            "paho.mqtt.client",
            "custom_components",
            "custom_components.ceza_stove",
            "custom_components.ceza_stove.api",
        )
        modules = {name: types.ModuleType(name) for name in names}
        cls.modules_patch = patch.dict(sys.modules, modules)
        cls.modules_patch.start()
        cls.addClassCleanup(cls.modules_patch.stop)

        mqtt = modules["paho.mqtt.client"]
        mqtt.CallbackAPIVersion = types.SimpleNamespace(VERSION2=2)
        mqtt.MQTTv311 = 4
        mqtt.Client = Mock()
        api = modules["custom_components.ceza_stove.api"]
        api.TIMEOUT = 30
        api.CezaAuthError = type("CezaAuthError", (Exception,), {})
        api.CezaClient = object
        api.clean = lambda values: {key: str(value).strip() for key, value in values.items()}

        spec = importlib.util.spec_from_file_location(
            "custom_components.ceza_stove.listener", COMPONENT / "listener.py"
        )
        assert spec is not None and spec.loader is not None
        cls.listener_module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.listener_module
        spec.loader.exec_module(cls.listener_module)
        cls.mqtt = mqtt

    def run_messages(self, mac, messages):
        info = {
            "pubTopic": "out", "subTopic": "in", "clientId": "client",
            "username": "user", "password": "password", "tls": False, "host": "host",
            "port": 1883,
        }
        api = Mock()
        api.register.return_value = (info, datetime.now(timezone.utc) + timedelta(hours=1))
        on_statuses = Mock()
        listener = self.listener_module.CezaListener(api, mac, True, on_statuses, Mock())
        mqtt_client = Mock()
        self.mqtt.Client.return_value = mqtt_client

        def deliver():
            for payload in messages:
                mqtt_client.on_message(None, None, types.SimpleNamespace(payload=payload))
            listener.stop()

        mqtt_client.loop_start.side_effect = deliver
        listener._listen_once()
        return on_statuses

    def test_routes_updates_only_to_matching_stove(self):
        messages = [
            json.dumps({"type": "StoveStatus", "stoveStatus": {
                "values": {"D507": "104"}, "macaddr": "aa:bb:cc:dd:ee:01"
            }}),
            json.dumps({"type": "StoveStatus", "stoveStatus": {
                "values": {"D507": "117"}, "macaddr": "AA:BB:CC:DD:EE:02"
            }}),
        ]
        first = self.run_messages("AA:BB:CC:DD:EE:01", messages)
        second = self.run_messages("AA:BB:CC:DD:EE:02", messages)
        first.assert_called_once_with({"D507": "104"})
        second.assert_called_once_with({"D507": "117"})

    def test_rejects_missing_or_invalid_mac(self):
        messages = [
            json.dumps({"stoveStatus": {"values": {"D507": "104"}}}),
            json.dumps({"stoveStatus": {"values": {"D507": "104"}, "macaddr": None}}),
            json.dumps({"stoveStatus": {"values": {"D507": "104"}, "macaddr": ""}}),
            json.dumps({"stoveStatus": {"values": {"D507": "104"}, "macaddr": 123}}),
        ]
        with self.assertLogs(self.listener_module.__name__, level="WARNING"):
            on_statuses = self.run_messages("AA:BB:CC:DD:EE:01", messages)
        on_statuses.assert_not_called()

    def test_ignores_invalid_payload(self):
        messages = ["not json", json.dumps({"stoveStatus": {"macaddr": "AA:BB:CC:DD:EE:01"}})]
        on_statuses = self.run_messages("AA:BB:CC:DD:EE:01", messages)
        on_statuses.assert_not_called()
