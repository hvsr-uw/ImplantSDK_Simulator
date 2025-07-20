from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class ChargerState(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    CHARGING = "charging"
    FULL = "full"


class RecorderState(str, Enum):
    IDLE = "idle"
    RECORDING = "recording"
    UPLOADING = "uploading"
    FAULTED = "faulted"


class ConnectionState(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    FAULTED = "faulted"


@dataclass(frozen=True)
class StatusPayload:
    connection_state: ConnectionState
    battery_level: int
    charger_state: ChargerState
    recorder_state: RecorderState
    firmware_version: str
    active_faults: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecorderEventPayload:
    event_id: str
    sample_count: int
    metadata: dict[str, Any]


@dataclass(frozen=True)
class ChargerEventPayload:
    charger_state: ChargerState
    battery_level: int


@dataclass(frozen=True)
class ErrorPayload:
    code: str
    message: str


def to_json_bytes(value: Any) -> bytes:
    def normalize(obj: Any) -> Any:
        if isinstance(obj, Enum):
            return obj.value
        if isinstance(obj, tuple):
            return list(obj)
        return obj

    if hasattr(value, "__dataclass_fields__"):
        value = asdict(value)
    return json.dumps(value, default=normalize, sort_keys=True, separators=(",", ":")).encode("utf-8")


def from_json_bytes(raw: bytes) -> dict[str, Any]:
    try:
        decoded = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("payload is not valid JSON") from exc
    if not isinstance(decoded, dict):
        raise ValueError("payload JSON must be an object")
    return decoded
