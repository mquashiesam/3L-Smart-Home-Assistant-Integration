"""Pure protocol helpers for the 3L Smart BLE blind protocol.

Mirrors com.smart.bletimer.ble.DataCommon from the Android app.
No Home Assistant or bleak imports here so this can be unit tested on its own.
"""

from __future__ import annotations

from datetime import datetime

from .const import (
    ACTION_BYTES,
    AUTH_NOTIFICATION,
    DEFAULT_CONTROL_TYPE,
    HEADER,
    POSITION_NOTIFICATIONS,
)


def _action_byte(action: str, control_type: int) -> int:
    try:
        return ACTION_BYTES[action][control_type]
    except KeyError:
        return ACTION_BYTES[action][DEFAULT_CONTROL_TYPE]


def action_frame(action: str, control_type: int = DEFAULT_CONTROL_TYPE) -> bytes:
    """Return an open / close / stop frame.

    DataCommon.getUpData / getDownData / getPauseData: header + cmd + 03 01.
    """
    if action not in ACTION_BYTES:
        raise ValueError(f"Unknown action: {action}")
    return HEADER + bytes((_action_byte(action, control_type), 0x03, 0x01))


def time_frame(now: datetime | None = None) -> bytes:
    """DataCommon.updateDeviceTime(): header + 02 00 + y m d h m s (year - 2000)."""
    now = now or datetime.now()
    return HEADER + bytes(
        (
            0x02,
            0x00,
            now.year - 2000,
            now.month,
            now.day,
            now.hour,
            now.minute,
            now.second,
        )
    )


def position_frame(
    percent: float,
    control_type: int = DEFAULT_CONTROL_TYPE,
    *,
    scale: str = "percent",
    invert: bool = False,
) -> bytes:
    """Build a 'go to position' frame.

    DataCommon.getMoreCollectPosData(pos, controlType):
        FF 78 EA 41 <cmd> 03 <lo> <hi>

    ``scale="percent"`` sends 0..100 as the 16-bit value (as the app's
    roller-blind slider does with 100 - slider). ``scale="tenths"`` sends
    0..1000 (as DataCommon.getThousandthPosData does). The app maps a value
    of exactly 5 to 0; we replicate that quirk for the percent scale.
    """
    value = 100 - percent if invert else percent
    value = max(0.0, min(100.0, value))

    if scale == "tenths":
        raw = round(value * 10)
    else:
        raw = round(value)
        if raw == 5:
            raw = 0

    return HEADER + bytes(
        (_action_byte("position", control_type), 0x03, raw & 0xFF, (raw >> 8) & 0xFF)
    )


def parse_notification(data: bytes) -> dict[str, object] | None:
    """Parse a status notification.

    Returns a dict with ``kind`` and optional ``position`` (0..100),
    ``authenticated`` and ``raw``. Returns None for unrelated frames.
    """
    if data is None or len(data) < 7:
        return None

    command = data[4]

    if command == AUTH_NOTIFICATION:
        return {
            "kind": "auth",
            "authenticated": data[6] != 0,
            "raw": data.hex(),
        }

    if command in POSITION_NOTIFICATIONS:
        # Long frames (9+ bytes) report tenths of a percent in bytes 7/8.
        # Short frames report whole percent in byte 6.
        if len(data) >= 9:
            tenths = data[7] | (data[8] << 8)
            position = min(100.0, tenths / 10)
        else:
            position = float(min(100, data[6]))

        return {"kind": "position", "position": position, "raw": data.hex()}

    return None
