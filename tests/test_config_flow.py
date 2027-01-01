"""Tests for stove discovery and selection without a Home Assistant runtime."""

import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

import probatio

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "ceza_stove"


class ConfigFlowTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        names = (
            "homeassistant",
            "homeassistant.config_entries",
            "homeassistant.const",
            "homeassistant.core",
            "homeassistant.helpers",
            "homeassistant.helpers.selector",
            "homeassistant.helpers.translation",
            "custom_components",
            "custom_components.ceza_stove",
        )
        modules = {name: types.ModuleType(name) for name in names}
        cls.modules_patch = patch.dict(sys.modules, modules)
        cls.modules_patch.start()
        cls.addClassCleanup(cls.modules_patch.stop)

        class ConfigFlow:
            def __init_subclass__(cls, **kwargs):
                super().__init_subclass__()

        class Selector:
            def __init__(self, config):
                self.config = config

            def __call__(self, value):
                if "options" in self.config:
                    return probatio.In([option["value"] for option in self.config["options"]])(value)
                return value

        config_entries = modules["homeassistant.config_entries"]
        config_entries.ConfigEntry = object
        config_entries.ConfigFlow = ConfigFlow
        config_entries.ConfigFlowResult = dict
        config_entries.OptionsFlowWithReload = type("OptionsFlowWithReload", (), {})
        const = modules["homeassistant.const"]
        const.CONF_EMAIL = "email"
        const.CONF_PASSWORD = "password"
        modules["homeassistant.core"].callback = lambda method: method
        selector = modules["homeassistant.helpers.selector"]
        selector.SelectOptionDict = dict
        selector.SelectSelector = Selector
        selector.SelectSelectorConfig = dict
        selector.TextSelector = Selector
        selector.TextSelectorConfig = dict
        selector.TextSelectorType = types.SimpleNamespace(EMAIL="email", PASSWORD="password")
        modules["homeassistant.helpers.translation"].async_get_translations = AsyncMock()

        def load(name):
            qualified = f"custom_components.ceza_stove.{name}"
            spec = importlib.util.spec_from_file_location(qualified, COMPONENT / f"{name}.py")
            assert spec is not None and spec.loader is not None
            result = importlib.util.module_from_spec(spec)
            sys.modules[qualified] = result
            spec.loader.exec_module(result)
            return result

        cls.api = load("api")
        load("const")
        cls.flow_module = load("config_flow")

    def setUp(self):
        self.stoves = [
            {"macaddress": "AA:00", "name": "Living room", "online": True},
            {"macaddress": "AA:01", "name": "Kitchen", "online": False},
        ]
        self.flow = self.flow_module.CezaConfigFlow()
        self.flow.hass = types.SimpleNamespace(
            async_add_executor_job=AsyncMock(side_effect=lambda func: func()),
            config=types.SimpleNamespace(language="en"),
        )
        self.translations = patch.object(
            self.flow_module, "async_get_translations", new_callable=AsyncMock,
            side_effect=self.get_translations,
        )
        self.translations_mock = self.translations.start()
        self.addCleanup(self.translations.stop)
        self.flow.async_show_form = Mock(side_effect=lambda **kwargs: kwargs)
        self.flow.async_abort = Mock(side_effect=lambda **kwargs: kwargs)
        self.flow.async_set_unique_id = AsyncMock()
        self.flow._abort_if_unique_id_configured = Mock()
        self.flow.async_create_entry = Mock(side_effect=lambda **kwargs: kwargs)
        self.client = Mock()
        self.client.get_stoves.return_value = self.stoves
        self.client_patch = patch.object(
            self.flow_module, "CezaClient", return_value=self.client
        )
        self.client_patch.start()
        self.addCleanup(self.client_patch.stop)

    @staticmethod
    async def get_translations(hass, language, category, integrations):
        labels = {}
        for locale in ("en", language):
            path = COMPONENT / "translations" / f"{locale}.json"
            if path.exists():
                resources = json.loads(path.read_text(encoding="utf-8"))
                labels.update(resources["selector"]["stove_status"]["options"])
        return {
            f"component.ceza_stove.selector.stove_status.options.{key}": value
            for key, value in labels.items()
        }

    def test_api_returns_stove_details(self):
        client = self.api.CezaClient("example", "hash", "device")
        client._request = Mock(return_value=Mock(json=Mock(return_value={
            "stoves": [{**self.stoves[0], "wifiName": "private", "localIP": "private"}]
        })))
        self.assertEqual(client.get_stoves(), [self.stoves[0]])

    def test_api_rejects_malformed_stove_details(self):
        client = self.api.CezaClient("example", "hash", "device")
        for stove in (
            {"macaddress": "AA:00", "name": "Living room"},
            {"macaddress": "AA:00", "name": "Living room", "online": "false"},
            {"macaddress": "", "name": "Living room", "online": True},
        ):
            with self.subTest(stove=stove):
                client._request = Mock(return_value=Mock(json=Mock(return_value={"stoves": [stove]})))
                with self.assertRaises(self.api.CezaError):
                    client.get_stoves()

    def test_api_rejects_invalid_list_response(self):
        client = self.api.CezaClient("example", "hash", "device")
        for data in ({}, {"stoves": None}, {"stoves": [None]}):
            with self.subTest(data=data):
                client._request = Mock(return_value=Mock(json=Mock(return_value=data)))
                with self.assertRaises(self.api.CezaError):
                    client.get_stoves()

    async def test_stove_picker_lists_details_and_stores_selected_mac(self):
        result = await self.flow.async_step_user({"email": "example", "password": "password"})
        self.assertEqual(result["step_id"], "stove")
        schema = result["data_schema"]
        selector = next(iter(schema.schema.values()))
        self.assertEqual(selector.config["options"], [
            {"value": "AA:00", "label": "Living room (AA:00) - Online"},
            {"value": "AA:01", "label": "Kitchen (AA:01) - Offline"},
        ])
        self.assertEqual(schema({"mac": "AA:01"}), {"mac": "AA:01"})
        with self.assertRaises(probatio.Invalid):
            schema({"mac": "unknown"})
        result = await self.flow.async_step_stove({"mac": "AA:01"})
        self.flow.async_set_unique_id.assert_awaited_once_with("AA:01")
        self.flow._abort_if_unique_id_configured.assert_called_once()
        self.assertEqual(result["data"]["mac"], "AA:01")
        self.assertNotIn("name", result["data"])
        self.assertNotIn("online", result["data"])

    async def test_single_stove_also_shows_picker(self):
        self.client.get_stoves.return_value = self.stoves[:1]
        result = await self.flow.async_step_user({"email": "example", "password": "password"})
        self.assertEqual(result["step_id"], "stove")

    async def test_stove_picker_uses_configured_language(self):
        self.flow.hass.config.language = "pt"
        result = await self.flow.async_step_user({"email": "example", "password": "password"})
        selector = next(iter(result["data_schema"].schema.values()))
        self.assertEqual(selector.config["options"], [
            {"value": "AA:00", "label": "Living room (AA:00) - Conectado"},
            {"value": "AA:01", "label": "Kitchen (AA:01) - Desconectado"},
        ])
        self.translations_mock.assert_awaited_once_with(
            self.flow.hass, "pt", "selector", integrations={"ceza_stove"}
        )

    async def test_stove_picker_uses_english_fallback(self):
        self.flow.hass.config.language = "xx"
        result = await self.flow.async_step_user({"email": "example", "password": "password"})
        selector = next(iter(result["data_schema"].schema.values()))
        self.assertEqual(selector.config["options"][0]["label"], "Living room (AA:00) - Online")
        self.assertEqual(selector.config["options"][1]["label"], "Kitchen (AA:01) - Offline")

    async def test_no_stoves_aborts(self):
        self.client.get_stoves.return_value = []
        result = await self.flow.async_step_user({"email": "example", "password": "password"})
        self.assertEqual(result["reason"], "no_stoves")

    async def test_reauthentication_preserves_existing_entry(self):
        data = {
            "email": "example", "password_md5": "old", "device_id": "id", "mac": "AA:01"
        }
        entry = types.SimpleNamespace(data=data)
        self.flow._get_reauth_entry = Mock(return_value=entry)
        self.flow.async_update_reload_and_abort = Mock(return_value={"type": "abort"})
        result = await self.flow.async_step_reauth_confirm({"password": "new"})
        self.assertEqual(result, {"type": "abort"})
        updated = self.flow.async_update_reload_and_abort.call_args.kwargs["data"]
        self.assertEqual(updated["mac"], "AA:01")
        self.assertEqual(updated["device_id"], "id")
        self.assertNotEqual(updated["password_md5"], "old")
