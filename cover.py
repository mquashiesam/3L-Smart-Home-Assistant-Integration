"""Cover platform for 3L Smart blinds."""

from __future__ import annotations

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ADDRESS, CONF_NAME, DOMAIN
from .coordinator import BfuBlindCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BfuBlindCoordinator = hass.data[DOMAIN][entry.entry_id]
    name = entry.data.get(CONF_NAME) or entry.data[CONF_ADDRESS]
    async_add_entities([BfuBlindCover(coordinator, entry.entry_id, name)])


class BfuBlindCover(CoordinatorEntity[BfuBlindCoordinator], CoverEntity):
    """A blind controlled over the app's BLE GATT protocol."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = CoverDeviceClass.BLIND
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(
        self, coordinator: BfuBlindCoordinator, entry_id: str, name: str
    ) -> None:
        super().__init__(coordinator)
        address = coordinator.client.address
        self._attr_unique_id = f"{DOMAIN}_{address.lower().replace(':', '')}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            name=name,
            manufacturer="Shenzhen BOFU Smart Co., Ltd.",
            model=f"3L Smart (control type {coordinator.client.control_type})",
        )

    @property
    def current_cover_position(self) -> int | None:
        position = (self.coordinator.data or {}).get("position")
        return None if position is None else round(position)

    @property
    def is_closed(self) -> bool | None:
        position = self.current_cover_position
        return None if position is None else position <= 0

    async def async_open_cover(self) -> None:
        await self.coordinator.async_send(
            self.coordinator.client.open_frame(), assumed_position=100
        )

    async def async_close_cover(self) -> None:
        await self.coordinator.async_send(
            self.coordinator.client.close_frame(), assumed_position=0
        )

    async def async_stop_cover(self) -> None:
        # The app uses the pause frame (cmd 5F / C1 etc. per control type)
        # for the stop button.
        await self.coordinator.async_send(
            self.coordinator.client.stop_frame(), assumed_position=None
        )

    async def async_set_cover_position(self, position: int, **kwargs: object) -> None:
        await self.coordinator.async_send(
            self.coordinator.client.position_command_frame(position),
            assumed_position=position,
        )
