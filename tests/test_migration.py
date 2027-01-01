"""Tests for config entry migration without a Home Assistant runtime."""

import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "ceza_stove"


class MigrationTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        names = (
            "homeassistant",
            "homeassistant.const",
            "homeassistant.core",
            "custom_components",
            "custom_components.ceza_stove",
            "custom_components.ceza_stove.api",
            "custom_components.ceza_stove.const",
            "custom_components.ceza_stove.coordinator",
            "custom_components.ceza_stove.listener",
        )
        modules = {name: types.ModuleType(name) for name in names}
        cls.modules_patch = patch.dict(sys.modules, modules)
        cls.modules_patch.start()
        cls.addClassCleanup(cls.modules_patch.stop)

        modules["homeassistant.const"].CONF_EMAIL = "email"
        modules["homeassistant.const"].CONF_USERNAME = "username"
        modules["homeassistant.const"].Platform = types.SimpleNamespace(
            BINARY_SENSOR="binary_sensor", NUMBER="number", SENSOR="sensor", SWITCH="switch"
        )
        modules["homeassistant.core"].HomeAssistant = object
        modules["custom_components.ceza_stove.api"].CezaClient = object
        const = modules["custom_components.ceza_stove.const"]
        const.CONF_DEVICE_ID = "device_id"
        const.CONF_PASSWORD_MD5 = "password_md5"
        const.CONF_VERIFY_SSL = "verify_ssl"
        coordinator = modules["custom_components.ceza_stove.coordinator"]
        coordinator.CezaConfigEntry = object
        coordinator.CezaCoordinator = object
        modules["custom_components.ceza_stove.listener"].CezaListener = object

        spec = importlib.util.spec_from_file_location(
            "custom_components.ceza_stove", COMPONENT / "__init__.py",
            submodule_search_locations=[str(COMPONENT)],
        )
        assert spec is not None and spec.loader is not None
        cls.integration = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.integration
        spec.loader.exec_module(cls.integration)

    async def test_v1_entries_are_migrated(self):
        for data, expected in (
            ({"username": "old", "device_id": "id"}, {"email": "old", "device_id": "id"}),
            (
                {"username": "old", "device_id": "id", "password_md5": "hash", "mac": "AA:00"},
                {"email": "old", "device_id": "id", "password_md5": "hash", "mac": "AA:00"},
            ),
            ({"email": "new", "device_id": "id"}, {"email": "new", "device_id": "id"}),
            ({"username": "old", "email": "new"}, {"email": "new"}),
        ):
            with self.subTest(data=data):
                entry = types.SimpleNamespace(version=1, data=types.MappingProxyType(data))
                hass = types.SimpleNamespace(config_entries=Mock())
                self.assertTrue(await self.integration.async_migrate_entry(hass, entry))
                hass.config_entries.async_update_entry.assert_called_once_with(
                    entry, data=expected, version=2
                )
                self.assertEqual(dict(entry.data), data)

    async def test_current_and_future_versions_are_not_changed(self):
        for version, expected in ((2, True), (3, False)):
            with self.subTest(version=version):
                entry = types.SimpleNamespace(version=version, data={"email": "new"})
                hass = types.SimpleNamespace(config_entries=Mock())
                self.assertEqual(
                    await self.integration.async_migrate_entry(hass, entry), expected
                )
                hass.config_entries.async_update_entry.assert_not_called()

    async def test_setup_passes_stove_mac_to_listener(self):
        coordinator = types.SimpleNamespace(
            mac="AA:BB:CC:DD:EE:01",
            async_config_entry_first_refresh=AsyncMock(),
            async_merge=Mock(),
        )
        hass = types.SimpleNamespace(
            config_entries=types.SimpleNamespace(async_forward_entry_setups=AsyncMock()),
            loop=Mock(),
        )
        entry = types.SimpleNamespace(
            data={
                "email": "example", "password_md5": "hash", "device_id": "id",
                "mac": "AA:BB:CC:DD:EE:01",
            },
            options={},
            async_start_reauth=Mock(),
            async_on_unload=Mock(),
        )
        with (
            patch.object(self.integration, "CezaClient") as create_client,
            patch.object(self.integration, "CezaCoordinator", return_value=coordinator) as create_coordinator,
            patch.object(self.integration, "CezaListener") as listener,
        ):
            self.assertTrue(await self.integration.async_setup_entry(hass, entry))
        create_coordinator.assert_called_once_with(hass, entry, create_client.return_value)
        self.assertEqual(listener.call_args.args[1], coordinator.mac)
