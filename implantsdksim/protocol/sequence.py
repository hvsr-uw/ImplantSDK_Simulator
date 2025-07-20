from __future__ import annotations


class SequenceGenerator:
    def __init__(self, start: int = 1) -> None:
        self._next = start & 0xFFFF

    def next(self) -> int:
        value = self._next
        self._next = (self._next + 1) & 0xFFFF
        if self._next == 0:
            self._next = 1
        return value
