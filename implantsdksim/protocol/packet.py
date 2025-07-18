from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


MAGIC = 0xA5
HEADER_SIZE = 7
FRAME_OVERHEAD = HEADER_SIZE + 1
MAX_PAYLOAD_BYTES = 4096


class PacketType(IntEnum):
    HELLO = 0x01
    HELLO_ACK = 0x02
    STATUS_REQUEST = 0x03
    STATUS_RESPONSE = 0x04
    START_RECORDING = 0x05
    STOP_RECORDING = 0x06
    RECORDER_EVENT = 0x07
    CHARGER_EVENT = 0x08
    ACK = 0x09
    NACK = 0x0A
    FAULT = 0x0B
    DATA_CHUNK = 0x0C
    CLEAR_FAULTS = 0x0D
    PING = 0x0E
    PONG = 0x0F


@dataclass(frozen=True)
class Packet:
    packet_type: PacketType
    sequence_id: int
    payload: bytes = b""
    protocol_version: int = 1

    def __post_init__(self) -> None:
        if not 0 <= self.sequence_id <= 0xFFFF:
            raise ValueError("sequence_id must fit uint16")
        if not 0 <= self.protocol_version <= 0xFF:
            raise ValueError("protocol_version must fit uint8")
        if len(self.payload) > MAX_PAYLOAD_BYTES:
            raise ValueError(f"payload exceeds {MAX_PAYLOAD_BYTES} bytes")
