from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from implantsdksim.protocol.packet import PacketType


class CommandName(str, Enum):
    HELLO = "hello"
    STATUS = "status"
    START_RECORDING = "start_recording"
    STOP_RECORDING = "stop_recording"
    CHARGER_EVENT = "charger_event"
    FAULT = "fault"
    CLEAR_FAULTS = "clear_faults"
    PING = "ping"
    SEND = "send"


@dataclass(frozen=True)
class DeviceCommand:
    name: CommandName
    payload: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_scenario(cls, action: str, payload: dict[str, Any] | None = None) -> "DeviceCommand":
        try:
            command_name = CommandName(action)
        except ValueError as exc:
            raise ValueError(f"unknown scenario action: {action}") from exc
        return cls(command_name, payload or {})

    def packet_type(self) -> PacketType:
        mapping = {
            CommandName.HELLO: PacketType.HELLO,
            CommandName.STATUS: PacketType.STATUS_REQUEST,
            CommandName.START_RECORDING: PacketType.START_RECORDING,
            CommandName.STOP_RECORDING: PacketType.STOP_RECORDING,
            CommandName.CHARGER_EVENT: PacketType.CHARGER_EVENT,
            CommandName.FAULT: PacketType.FAULT,
            CommandName.CLEAR_FAULTS: PacketType.CLEAR_FAULTS,
            CommandName.PING: PacketType.PING,
        }
        if self.name is CommandName.SEND:
            return PacketType[str(self.payload["packet_type"])]
        return mapping[self.name]
