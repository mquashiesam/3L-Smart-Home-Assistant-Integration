"""Constants for the 3L Smart blinds integration.

Reverse engineered from 3L Smart v1.6.93 (com.smart.LLLSmartNew),
BLE protocol implemented in com.smart.bletimer.ble.DataCommon.
"""

from __future__ import annotations

DOMAIN = "three_l_smart"

# GATT UUIDs (com.smart.bletimer.ble.BLEAgreement)
SERVICE_UUID = "00010203-0405-0607-0809-0a0b0c0d1910"
NOTIFY_UUID = "00010304-0405-0607-0809-0a0b0c0d1910"
WRITE_UUID = "00010405-0405-0607-0809-0a0b0c0d1910"

HEADER = bytes((0xFF, 0x78, 0xEA, 0x41))

# DataCommon.pass(PassUtils.getPass(uid)) -- password is a fixed literal
# regardless of the account uid in v1.6.93.
PASSWORD_FRAME = bytes((0xFF, 0x03, 0x03, 0x03, 0x03, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06))

# DataCommon.getLocation(): query current position / status.
QUERY_FRAME = HEADER + bytes((0xD1, 0x03, 0x01))

# Notification command bytes used for position reports.
POSITION_NOTIFICATIONS = (0xD1, 0xD2, 0xDA, 0xE0)
AUTH_NOTIFICATION = 0xD4

# DataCommon command byte per control type (1, 2, 3, 4).
ACTION_BYTES = {
    "open": {1: 0xC1, 2: 0xC2, 3: 0xC3, 4: 0xCF},
    "close": {1: 0x11, 2: 0x12, 3: 0x13, 4: 0x1F},
    "stop": {1: 0x51, 2: 0x52, 3: 0x53, 4: 0x5F},
    "position": {1: 0xB1, 2: 0xB2, 3: 0xB3, 4: 0xBF},
}

CONF_ADDRESS = "address"
CONF_NAME = "name"
CONF_CONTROL_TYPE = "control_type"
CONF_POSITION_SCALE = "position_scale"
CONF_INVERT_POSITION = "invert_position"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_CONTROL_TYPE = 4
DEFAULT_POSITION_SCALE = "percent"
DEFAULT_INVERT_POSITION = False
# 0 disables background polling; the blind is only connected on commands or manual refresh.
DEFAULT_SCAN_INTERVAL = 0

# Advertised local names accepted by DeviceTypeUtils.scanFilterDevice().
SUPPORTED_NAMES = (
    "ROLLER01", "ROLLER15Q", "ROLLER16", "ROLLER22", "ROLLER22Q",
    "ROLLER22G", "ROLLER22S", "ROLLER25", "ROLLER25AS", "ROLLER25G",
    "ROLLER25Q", "ROLLER25GQ", "ROLLER25S", "ROLLER27Q", "ROLLER35",
    "ROLLER35A", "ROLLER35Q", "ROLLER35AG", "ROLLER35GQ", "ROLLER35GQC",
    "TDBU01", "TDBU02", "TDBU24", "TDBU23Q", "TDBU24Q", "TDBU45",
    "CELLULAR01", "CELLULAR02", "CELLULAR23", "CELLULAR23Q",
    "CELLULAR23GQ", "CELLULAR24", "CELLULAR24Q", "VENETIAN23",
    "VENETIAN23Q", "VENETIAN23G", "VENETIAN23GQ", "WOOD01", "WOOD50",
    "WOOD50T", "WOOD50G", "WOOD50Q", "WOOD50GQ", "VERTICAL01",
    "CURTAIN01", "BO8888", "BFWX", "HD0100", "HD0101", "HD0300",
    "HD0800", "HD1200", "HD2900", "HD3700", "HD3900", "TS2600",
    "TS2900", "TS3000",
)
