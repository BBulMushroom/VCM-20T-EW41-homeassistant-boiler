"""Boiler activity, plus raw diagnostics and the main-controller mode label."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from .entity import EW41Entity
from .protocol import ROOM_ORDER, OperatingMode

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([EW41StatusSensor(coordinator)] + [
        EW41DiagnosticSensor(coordinator, key, name) for key, name in (
            ("room_mask", "난방 RAW [06]"),
            ("mode_value", "메인 모드 RAW [09]"),
            ("raw", "수신 패킷"),
            ("mode_label", "메인 모드 상태"),
        )
    ])


class EW41StatusSensor(EW41Entity, SensorEntity):
    """Whole-boiler state. The main mode alone does not cover other rooms' heating."""

    def __init__(self, coordinator):
        super().__init__(coordinator, "boiler_status", "보일러 상태")

    @property
    def native_value(self):
        status = self.coordinator.data
        return status.activity_label if status is not None else None

    @property
    def icon(self):
        status = self.coordinator.data
        if status is None:
            return "mdi:water-boiler-alert"
        if status.heating_rooms:
            return "mdi:fire"
        if status.mode == OperatingMode.HOTWATER_ONLY:
            return "mdi:water-boiler"
        return "mdi:water-boiler-off"

    @property
    def extra_state_attributes(self):
        attributes = super().extra_state_attributes
        status = self.coordinator.data
        if status is not None:
            attributes.update({
                "heating_rooms": [room.label for room in status.heating_rooms],
                "away_rooms": [room.label for room in ROOM_ORDER if status.is_away(room)],
                "reserved_rooms": [room.label for room in ROOM_ORDER if status.is_reserved(room)],
                "main_mode": status.mode_label,
            })
        return attributes


class EW41DiagnosticSensor(EW41Entity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, key, name):
        super().__init__(coordinator, f"diagnostic_{key}", name)
        self.key = key

    @property
    def native_value(self):
        status = self.coordinator.data
        if status is None:
            return None
        value = getattr(status, self.key)
        if self.key == "raw":
            return value.hex(" ").upper()
        if self.key in ("room_mask", "mode_value"):
            return f"{value:02X}"
        return value
