from __future__ import annotations

from collections import deque


class ScriptedTransport:
    """Test fake that returns preloaded response batches and records requests."""

    def __init__(self, response_batches: list[list[bytes]]) -> None:
        self.response_batches = deque(response_batches)
        self.requests: list[bytes] = []

    def exchange(self, request: bytes) -> list[bytes]:
        self.requests.append(request)
        if not self.response_batches:
            return []
        return self.response_batches.popleft()
