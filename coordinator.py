"""BLE communication and Home Assistant coordinator for 3L Smart blinds."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from bleak import BleakClient, BleakError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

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
    NOTIFY_UUID,
    PASSWORD_FRAME,
    QUERY_FRAME,
    WRITE_UUID,
)
from .protocol import action_frame, parse_notification, position_frame, time_frame

_LOGGER = logging.getLogger(__name__)


class BlindAuthError(Exception):
    """The blind rejected the fixed BLE password."""


class BfuBlindClient:
    """Low-level BLE client speaking the 3L Smart framing protocol."""

    def __init__(
        self,
        address: str,
        *,
        control_type: int = DEFAULT_CONTROL_TYPE,
        position_scale: str = DEFAULT_POSITION_SCALE,
        invert_position: bool = DEFAULT_INVERT_POSITION,
    ) -> None:
        self.address = address
        self.control_type = control_type
        self.position_scale = position_scale
        self.invert_position = invert_position

        self.position: float | None = None
        self._auth_ok: bool | None = None
        self._client: BleakClient | None = None
        self._status_event = asyncio.Event()
        self._lock = asyncio.Lock()

    def _on_notification(self, _sender: Any, data: bytearray) -> None:
        parsed = parse_notification(bytes(data))
        if parsed is None:
            _LOGGER.debug("%s: unparsed notification %s", self.address, bytes(data).hex(" "))
            return

        _LOGGER.debug("%s: notification %s", self.address, parsed)
        if parsed["kind"] == "position":
            raw = float(parsed["position"])
            self.position = 100.0 - raw if self.invert_position else raw
            self._status_event.set()
        elif parsed["kind"] == "auth":
            self._auth_ok = bool(parsed["authenticated"])
            self._status_event.set()

    @property
    def connected(self) -> bool:
        return self._client is not None and self._client.is_connected

    async def _write(self, frame: bytes) -> None:
        if not self.connected or self._client is None:
            raise BleakError("Blind is not connected")
        _LOGGER.debug("%s: write %s", self.address, frame.hex(" "))
        await self._client.write_gatt_char(WRITE_UUID, frame, response=False)

    async def _wait_status(self, timeout: float = 4.0) -> None:
        # Callers must clear the event *before* writing the request so a fast
        # notification is not lost between write and wait.
        try:
            await asyncio.wait_for(self._status_event.wait(), timeout)
        except TimeoutError as exc:
            raise TimeoutError(f"No status response from {self.address}") from exc

    async def connect(self) -> None:
        """Connect, enable notifications, authenticate and sync the clock."""
        if self.connected:
            return

        self._client = BleakClient(self.address, timeout=15.0)
        await self._client.connect()
        await self._client.start_notify(NOTIFY_UUID, self._on_notification)

        # Password response arrives on the status characteristic (cmd D4).
        self._auth_ok = None
        self._status_event.clear()
        await self._write(PASSWORD_FRAME)
        try:
            await asyncio.wait_for(self._status_event.wait(), 4.0)
        except TimeoutError:
            # Some firmware variants never send an explicit auth ack.
            _LOGGER.debug("%s: no auth acknowledgement", self.address)
        else:
            # A D4 frame with data[6] == 0 means "password wrong".
            if self._auth_ok is False:
                await self.disconnect()
                raise BlindAuthError(f"Blind {self.address} rejected the password")

        await self._write(time_frame())
        await asyncio.sleep(0.25)

    async def disconnect(self) -> None:
        client = self._client
        self._client = None
        if client is not None and client.is_connected:
            try:
                await client.disconnect()
            except BleakError:
                pass

    async def async_query(self) -> float | None:
        """Ask the blind for its current position and wait for the report."""
        async with self._lock:
            try:
                if not self.connected:
                    await self.disconnect()
                    await self.connect()
                self._status_event.clear()
                await self._write(QUERY_FRAME)
                await self._wait_status()
                return self.position
            except (BleakError, TimeoutError):
                raise
            finally:
                await self.disconnect()

    async def async_command(self, frame: bytes) -> None:
        """Send a command frame, reopening the connection if necessary."""
        async with self._lock:
            try:
                if not self.connected:
                    await self.disconnect()
                    await self.connect()
                await self._write(frame)
            except BleakError:
                raise
            finally:
                await self.disconnect()

    def open_frame(self) -> bytes:
        return action_frame("open", self.control_type)

    def close_frame(self) -> bytes:
        return action_frame("close", self.control_type)

    def stop_frame(self) -> bytes:
        return action_frame("stop", self.control_type)

    def position_command_frame(self, percent: int) -> bytes:
        return position_frame(
            percent,
            self.control_type,
            scale=self.position_scale,
            invert=self.invert_position,
        )


class BfuBlindCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll and publish the state of one blind."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.client = BfuBlindClient(
            entry.data[CONF_ADDRESS],
            control_type=entry.options.get(CONF_CONTROL_TYPE, DEFAULT_CONTROL_TYPE),
            position_scale=entry.options.get(
                CONF_POSITION_SCALE, DEFAULT_POSITION_SCALE
            ),
            invert_position=entry.options.get(
                CONF_INVERT_POSITION, DEFAULT_INVERT_POSITION
            ),
        )
        super().__init__(
            hass,
            _LOGGER,
            name=entry.data.get("name", entry.data[CONF_ADDRESS]),
            update_interval=None,
        )

    @property
    def scan_interval(self) -> int:
        return self.entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

    async def async_config_entry_first_refresh(self) -> None:
        interval = self.scan_interval
        self.update_interval = timedelta(seconds=interval) if interval > 0 else None
        if self.update_interval is None:
            # Passive mode: do not connect at startup. Entities start unknown and
            # update only after a command, manual refresh, or when polling is enabled.
            self.async_set_updated_data({"position": None})
            return
        await super().async_config_entry_first_refresh()

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            position = await self.client.async_query()
        except (BleakError, TimeoutError, BlindAuthError) as exc:
            raise UpdateFailed(f"BLE communication failed: {exc}") from exc
        return {"position": position}

    async def async_shutdown(self) -> None:
        await self.client.disconnect()

    async def async_send(self, frame: bytes, *, assumed_position: float | None) -> None:
        """Send a frame and update state optimistically."""
        try:
            await self.client.async_command(frame)
        except (BleakError, TimeoutError) as exc:
            raise HomeAssistantError(f"BLE command failed: {exc}") from exc

        if assumed_position is not None:
            self.async_set_updated_data({"position": assumed_position})

        # Only query the blind after a command when background polling is enabled.
        # In passive mode (scan interval 0), commands are connect->write->disconnect.
        if self.scan_interval > 0:
            self.hass.async_create_task(self.async_request_refresh())
        else:
            await self.client.disconnect()
