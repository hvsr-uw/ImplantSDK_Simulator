from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DecodeErrorCode(str, Enum):
    EMPTY = "empty"
    BAD_MAGIC = "bad_magic"
    TRUNCATED = "truncated"
    LENGTH_MISMATCH = "length_mismatch"
    BAD_CHECKSUM = "bad_checksum"
    UNKNOWN_TYPE = "unknown_type"
    BAD_PAYLOAD = "bad_payload"


@dataclass(frozen=True)
class ProtocolError(Exception):
    code: DecodeErrorCode
    message: str
    raw: bytes = b""

    def __str__(self) -> str:
        return f"{self.code.value}: {self.message}"
