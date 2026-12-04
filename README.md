# 3L Smart Blinds — Home Assistant Integration

A local Bluetooth Low Energy (BLE) integration for 3L Smart motorized blinds with Home Assistant. It controls blinds directly over BLE, without requiring a 3L Smart or Gizwits cloud account.

The integration was reverse engineered from the Android app `com.smart.LLLSmartNew` (v1.6.93, Shenzhen BOFU Smart). It implements the common BLE open/close/stop/position control path used by supported blind models.

## Features

- Native Home Assistant BLE control
- No cloud account, API key, or Gizwits credentials required
- Bluetooth discovery of nearby compatible blinds
- Manual setup by Bluetooth MAC address when needed
- Cover entity with:
  - Open
  - Close
  - Stop
  - Set position
- Position reporting from BLE notifications
- Configurable control type, position scale, and position inversion
- HACS-compatible repository layout

## Requirements

- Home Assistant 2026.11.3 or newer
- A Bluetooth adapter accessible to Home Assistant
- A compatible 3L Smart blind within Bluetooth range
- The blind’s Bluetooth MAC address, if automatic discovery does not find it

## Installation

### Manual installation

1. Copy the integration folder into your Home Assistant configuration directory:

   ```text
   config/custom_components/three_l_smart/
   ```

2. Restart Home Assistant.

3. Go to **Settings → Devices & services → Add integration**.

4. Search for **3L Smart Blinds**.

5. Nearby blinds should be discovered automatically. If not, add the blind manually using the Bluetooth MAC address shown in the 3L Smart app.

## How to copy files
### Install Samba Share
1. Open Home Assistant.

2. Go to Settings → Apps → Install app.

3. Search for Samba share.

4. Select it, then choose Install.

### Setup Samba Share
1. Open the installed Samba share app.

2. Go to its Configuration tab.

3. Set a Username and a strong Password—these are for accessing the network share, not necessarily your Home Assistant login.

4. Save the configuration.

5. On the Info tab, choose Start.

### Connect From Your Computer
Use your Home Assistant server’s IP address, for example:

- Windows: In File Explorer, enter \\homeassistant.local or \\192.168.1.50

- macOS: In Finder, choose Go → Connect to Server, then enter smb://homeassistant.local or smb://192.168.1.50

- Linux: In Files, enter smb://homeassistant.local or smb://192.168.1.50

Replace 192.168.1.50 with the actual IP address of your Home Assistant device. Sign in with the Samba username and password you configured.


## Configuration

After adding a blind, open its integration entry and select **Configure** to adjust:

| Option | Purpose |
|---|---|
| Control type | Selects the model-specific control variant, values 1–4 |
| Position scale | Adjusts how reported position values map to Home Assistant’s 0–100 percent range |
| Invert position | Reverses the reported position direction if open/close positions appear reversed |

If a blind responds incorrectly, try changing the control type first. Then adjust the position scale or enable position inversion as needed.

## Supported Commands

The integration uses the BLE command path recovered from the Android application.

| Action | BLE command |
|---|---|
| Open | `FF 78 EA 41 CF 03 01` |
| Close | `FF 78 EA 41 1F 03 01` |
| Stop | `FF 78 EA 41 5F 03 01` |
| Set position | `FF 78 EA 41 BF 03 LO HI` |

Position reports are received through BLE notifications using the `D1`, `D2`, `DA`, and `E0` notification paths.

The BLE password used by the protocol is the fixed value:

```text
01 02 03 04 05 06
```

It is independent of the user’s 3L Smart account UID.

## Protocol Documentation

Detailed reverse-engineering notes, including BLE GATT UUIDs, command framing, authentication behavior, and status notification parsing, are available in:

```text
PROTOCOL.md
```

## Repository Structure

| Path | Purpose |
|---|---|
| `custom_components/three_l_smart/` | Home Assistant custom integration, including config flow, cover entity, coordinator, protocol helpers, and translations |
| `PROTOCOL.md` | Full BLE protocol and reverse-engineering notes |
| `hacs.json` | HACS repository metadata |
| `tools/check_protocol.py` | Validates command-frame builders against values recovered from the APK |
| `tools/test_client.py` | Fake-BLE test for connection, authentication, query, and command flow |
| `tools/ha_validate.py` | Loads the integration in Home Assistant to validate its manifest and imports |

## Validation

The following checks have been completed:

- Protocol frame-builder checks pass
- Fake-BLE client connection, authentication, query, and command tests pass
- The integration loads successfully in Home Assistant 2026.11.3
- Bluetooth discovery matched 58 nearby devices during validation

## Important Limitations

The 3L Smart app supports several product families, including roller, cellular, venetian, top-down/bottom-up (TDBU), and day/night blinds.

This integration implements the common open, close, stop, and position control path shared by those products. It does not currently implement:

- Timers or schedules
- Slat tilt control
- Travel-limit configuration
- Firmware OTA updates
- Cloud-only features
- Model-specific advanced functions

This integration has not yet been validated against physical blinds. Model-specific behavior, especially control type, position scaling, and position direction, may require adjustment after real-hardware testing.

## Troubleshooting

### Blind is not discovered

- Ensure Bluetooth is enabled and available to Home Assistant
- Keep the blind powered and within Bluetooth range
- Restart Home Assistant after installing the integration
- Add the blind manually using its Bluetooth MAC address from the 3L Smart app

### Blind moves the wrong direction

- Open the integration configuration
- Enable **Invert position**

### Position appears incorrect

- Adjust **Position scale**
- Try a different **Control type**
- Confirm the blind reports position notifications

### Commands do nothing

- Confirm the blind is powered and responsive in the original 3L Smart app
- Verify the Bluetooth MAC address
- Restart Home Assistant
- Check Home Assistant logs for BLE connection or GATT errors

## Disclaimer

This project is an unofficial integration based on reverse engineering of the 3L Smart Android application. It is not affiliated with, endorsed by, or supported by Samba Share, Home Assistant, 3L Smart, Shenzhen BOFU Smart, or Gizwits.

Use at your own risk. Test commands carefully before relying on automated schedules or voice control.
