from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from implantsdksim.domain.models import Direction
from implantsdksim.domain.models import TraceRecord


class TraceStore(Protocol):
    def append(self, record: TraceRecord) -> None:
        ...

    def all(self) -> list[TraceRecord]:
        ...


class InMemoryTraceStore(TraceStore):
    def __init__(self) -> None:
        self._records: list[TraceRecord] = []

    def append(self, record: TraceRecord) -> None:
        self._records.append(record)

    def all(self) -> list[TraceRecord]:
        return list(self._records)


class JsonlTraceStore(TraceStore):
    def __init__(self, path: Path, overwrite: bool = False) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if overwrite:
            self.path.write_text("", encoding="utf-8")

    def append(self, record: TraceRecord) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.__dict__, sort_keys=True) + "\n")

    def all(self) -> list[TraceRecord]:
        if not self.path.exists():
            return []
        records: list[TraceRecord] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            item["direction"] = Direction(item["direction"])
            records.append(TraceRecord(**item))
        return records
