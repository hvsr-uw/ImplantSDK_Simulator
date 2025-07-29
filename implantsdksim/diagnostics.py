from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from implantsdksim.domain.models import TraceRecord


@dataclass(frozen=True)
class DiagnosticsSummary:
    total_frames: int
    malformed_frames: int
    by_packet_type: dict[str, int]
    by_result: dict[str, int]


def summarize_trace(records: list[TraceRecord]) -> DiagnosticsSummary:
    packet_types = Counter(record.packet_type for record in records)
    results = Counter(record.result for record in records)
    return DiagnosticsSummary(
        total_frames=len(records),
        malformed_frames=packet_types.get("MALFORMED", 0),
        by_packet_type=dict(sorted(packet_types.items())),
        by_result=dict(sorted(results.items())),
    )
