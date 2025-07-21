from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from time import time
from typing import Any

from implantsdksim.protocol.packet import Packet
from implantsdksim.protocol.payloads import ChargerState, ConnectionState, RecorderState


class Direction(str, Enum):
    HOST_TO_DEVICE = "host_to_device"
    DEVICE_TO_HOST = "device_to_host"


@dataclass
class DeviceState:
    connection_state: ConnectionState = ConnectionState.DISCONNECTED
    battery_level: int = 86
    charger_state: ChargerState = ChargerState.DISCONNECTED
    recorder_state: RecorderState = RecorderState.IDLE
    firmware_version: str = "sim-fw-2.4.1"
    last_sequence_id: int | None = None
    active_faults: list[str] = field(default_factory=list)
    boot_time: float = field(default_factory=time)
    handled_packets: int = 0
    dropped_responses: int = 0
    response_cache_size: int = 64

    def mark_handled(self) -> None:
        self.handled_packets += 1

    def is_recording_allowed(self) -> tuple[bool, str]:
        if self.connection_state is ConnectionState.OFFLINE:
            return False, "device is offline"
        if self.connection_state is ConnectionState.FAULTED:
            return False, "device is faulted"
        if self.battery_level < 15:
            return False, "battery below recording threshold"
        if self.charger_state in {ChargerState.CHARGING, ChargerState.FULL}:
            return False, "charger is active"
        return True, ""


@dataclass(frozen=True)
class TraceRecord:
    timestamp: float
    direction: Direction
    raw_hex: str
    packet_type: str
    sequence_id: int | None
    result: str
    detail: str = ""

    @classmethod
    def from_packet(cls, direction: Direction, raw: bytes, packet: Packet, result: str, detail: str = "") -> "TraceRecord":
        return cls(time(), direction, raw.hex(" "), packet.packet_type.name, packet.sequence_id, result, detail)

    @classmethod
    def malformed(cls, direction: Direction, raw: bytes, result: str, detail: str) -> "TraceRecord":
        return cls(time(), direction, raw.hex(" "), "MALFORMED", None, result, detail)


@dataclass(frozen=True)
class ScenarioStep:
    action: str
    packet_type: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    fault: str | None = None
    expect: str | None = None
    timeout_ms: int | None = None


@dataclass(frozen=True)
class Scenario:
    name: str
    seed: int
    steps: list[ScenarioStep]
    config: dict[str, Any] = field(default_factory=dict)
