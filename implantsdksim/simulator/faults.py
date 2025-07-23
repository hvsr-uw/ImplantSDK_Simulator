from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum

from implantsdksim.protocol.codec import corrupt_checksum, encode_packet
from implantsdksim.protocol.packet import Packet, PacketType


class FaultKind(str, Enum):
    DROP_RESPONSE = "drop_response"
    BAD_CHECKSUM = "bad_checksum"
    TRUNCATE = "truncate"
    UNKNOWN_TYPE = "unknown_type"
    DUPLICATE_RESPONSE = "duplicate_response"


@dataclass(frozen=True)
class FaultDecision:
    responses: list[bytes]
    detail: str = ""


class FaultInjector:
    def __init__(self, seed: int = 1) -> None:
        self.random = random.Random(seed)

    def apply(self, packet: Packet, fault: FaultKind | None) -> FaultDecision:
        raw = encode_packet(packet)
        if fault is None:
            return FaultDecision([raw])
        if fault is FaultKind.DROP_RESPONSE:
            return FaultDecision([], "response intentionally dropped")
        if fault is FaultKind.BAD_CHECKSUM:
            return FaultDecision([corrupt_checksum(raw)], "checksum intentionally corrupted")
        if fault is FaultKind.TRUNCATE:
            cut = max(1, len(raw) - self.random.randint(1, min(4, len(raw))))
            return FaultDecision([raw[:cut]], "response intentionally truncated")
        if fault is FaultKind.UNKNOWN_TYPE:
            malformed = bytearray(raw)
            malformed[2] = 0xFE
            malformed[-1] = sum(malformed[:-1]) & 0xFF
            return FaultDecision([bytes(malformed)], "response type intentionally unknown")
        if fault is FaultKind.DUPLICATE_RESPONSE:
            return FaultDecision([raw, raw], "response intentionally duplicated")
        return FaultDecision([raw])
