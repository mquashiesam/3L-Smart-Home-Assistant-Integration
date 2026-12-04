"""Config and options flows for the 3L Smart blinds integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_ADDRESS,
    CONF_CONTROL_TYPE,
    CONF_INVERT_POSITION,
    CONF_POSITION_SCALE,
    CONF_SCAN_INTERVAL,
    DEFAULT_CONTROL_TYPE,
    DEFAULT_INVERT_POSITION,
    DEFAULT_POSITION_SCALE,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SUPPORTED_NAMES,
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_CONTROL_TYPE, default=DEFAULT_CONTROL_TYPE): vol.In(
            {1: "Type 1", 2: "Type 2", 3: "Type 3", 4: "Type 4 (default)"}
        ),
        vol.Optional(CONF_POSITION_SCALE, default=DEFAULT_POSITION_SCALE): vol.In(
            {"percent": "Percent (0-100)", "tenths": "Tenths (0-1000)"}
        ),
        vol.Optional(
            CONF_INVERT_POSITION, default=DEFAULT_INVERT_POSITION
        ): cv.boolean,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=3600)
        ),
    }
)


class BfuBlindConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle configuration of a 3L Smart blind."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovery: dict[str, Any] = {}

    async def async_step_bluetooth(
        self, discovery_info: Any
    ) -> ConfigFlowResult:
        """Handle a blind discovered over Bluetooth."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery = {
            CONF_ADDRESS: discovery_info.address,
            CONF_NAME: discovery_info.name or discovery_info.address,
        }
        self.context["title_placeholders"] = {
            "name": self._discovery[CONF_NAME]
        }
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to confirm a discovered blind."""
        if user_input is not None:
            return self.async_create_entry(
                title=self._discovery[CONF_NAME], data=self._discovery
            )
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={
                "name": self._discovery[CONF_NAME],
                "address": self._discovery[CONF_ADDRESS],
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manually add a blind by Bluetooth MAC address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()
            if not address:
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME) or address,
                    data={CONF_ADDRESS: address, CONF_NAME: user_input.get(CONF_NAME) or address},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_ADDRESS): cv.string,
                vol.Optional(CONF_NAME, default=""): cv.string,
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BfuBlindOptionsFlow(config_entry)


class BfuBlindOptionsFlow(OptionsFlow):
    """Options for protocol variants and polling."""

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry

    async def async_init_step(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Backward-compatible alias used by older HA versions."""
        return await self.async_step_init(user_input)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {
            **self._entry.options,
            CONF_CONTROL_TYPE: self._entry.options.get(
                CONF_CONTROL_TYPE, DEFAULT_CONTROL_TYPE
            ),
            CONF_POSITION_SCALE: self._entry.options.get(
                CONF_POSITION_SCALE, DEFAULT_POSITION_SCALE
            ),
            CONF_INVERT_POSITION: self._entry.options.get(
                CONF_INVERT_POSITION, DEFAULT_INVERT_POSITION
            ),
            CONF_SCAN_INTERVAL: self._entry.options.get(
                CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
            ),
        }
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_CONTROL_TYPE, default=current[CONF_CONTROL_TYPE]
                ): vol.In({1: "Type 1", 2: "Type 2", 3: "Type 3", 4: "Type 4 (default)"}),
                vol.Optional(
                    CONF_POSITION_SCALE, default=current[CONF_POSITION_SCALE]
                ): vol.In({"percent": "Percent (0-100)", "tenths": "Tenths (0-1000)"}),
                vol.Optional(
                    CONF_INVERT_POSITION, default=current[CONF_INVERT_POSITION]
                ): cv.boolean,
                vol.Optional(
                    CONF_SCAN_INTERVAL, default=current[CONF_SCAN_INTERVAL]
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=3600)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)


__all__ = ["BfuBlindConfigFlow", "BfuBlindOptionsFlow", "SUPPORTED_NAMES"]
