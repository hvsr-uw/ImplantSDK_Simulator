from __future__ import annotations

from typing import Protocol


class Transport(Protocol):
    def exchange(self, request: bytes) -> list[bytes]:
        ...
