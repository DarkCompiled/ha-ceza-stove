"""UI setup, re-authentication and options."""

from __future__ import annotations

from collections.abc import Mapping
import secrets
from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_PASSWORD, CONF_EMAIL
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.translation import async_get_translations

from .api import CezaAuthError, CezaClient, CezaError, CezaStove, password_hash
from .const import (
    CONF_DEVICE_ID,
    CONF_MAC,
    CONF_PASSWORD_MD5,
    CONF_VERIFY_SSL,
    DOMAIN,
)

_USER_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_EMAIL): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.EMAIL,
                autocomplete="email",
            ),
        ),
        probatio.Required(probatio.Secret(CONF_PASSWORD)): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD,
                autocomplete="current-password",
            ),
        ),
    }
)

_REAUTH_SCHEMA = probatio.Schema(
    {
        probatio.Required(probatio.Secret(CONF_PASSWORD)): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD,
                autocomplete="current-password",
            ),
        ),
    }
)


class CezaConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 2

    def __init__(self) -> None:
        self._data: dict[str, str] = {}
        self._stoves: list[CezaStove] = []

    async def _async_check(self) -> str | None:
        """Log in and list the stoves. Return an error key on failure."""
        client = CezaClient(
            self._data[CONF_EMAIL],
            self._data[CONF_PASSWORD_MD5],
            self._data[CONF_DEVICE_ID],
        )
        try:
            self._stoves = await self.hass.async_add_executor_job(client.get_stoves)
        except CezaAuthError:
            return "invalid_auth"
        except CezaError:
            return "cannot_connect"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            self._data = {
                CONF_EMAIL: user_input[CONF_EMAIL],
                CONF_PASSWORD_MD5: password_hash(user_input[CONF_PASSWORD]),
                # A new ID, so this does not take over another client's session.
                CONF_DEVICE_ID: secrets.token_hex(4),
            }
            if error := await self._async_check():
                errors["base"] = error
            elif not self._stoves:
                return self.async_abort(reason="no_stoves")
            else:
                return await self.async_step_stove()

        return self.async_show_form(
            step_id="user",
            data_schema=_USER_SCHEMA,
            errors=errors,
        )

    async def async_step_stove(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return await self._async_finish(user_input[CONF_MAC])
        translations = await async_get_translations(
            self.hass, self.hass.config.language, "selector", integrations={DOMAIN}
        )
        online_label = translations[
            f"component.{DOMAIN}.selector.stove_status.options.online"
        ]
        offline_label = translations[
            f"component.{DOMAIN}.selector.stove_status.options.offline"
        ]
        return self.async_show_form(
            step_id="stove",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_MAC): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(
                                    value=stove["macaddress"],
                                    label=(
                                        f'{stove["name"]} ({stove["macaddress"]}) - '
                                        f'{online_label if stove["online"] else offline_label}'
                                    ),
                                )
                                for stove in self._stoves
                            ]
                        )
                    )
                }
            ),
        )

    async def _async_finish(self, mac: str) -> ConfigFlowResult:
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"Stove {mac}", data={**self._data, CONF_MAC: mac}
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            self._data = {
                **entry.data,
                CONF_PASSWORD_MD5: password_hash(user_input[CONF_PASSWORD]),
            }
            if error := await self._async_check():
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(entry, data=self._data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_REAUTH_SCHEMA,
            description_placeholders={CONF_EMAIL: entry.data[CONF_EMAIL]},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CezaOptionsFlow:
        return CezaOptionsFlow()


class CezaOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_VERIFY_SSL, True)
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_VERIFY_SSL, default=current): bool}
            ),
        )
