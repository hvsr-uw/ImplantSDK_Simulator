from __future__ import annotations

from collections import deque


class ReplayTransport:
    def __init__(self, responses: list[bytes]) -> None:
        self._responses = deque(responses)

    def exchange(self, request: bytes) -> list[bytes]:
        if not self._responses:
            return []
        return [self._responses.popleft()]
