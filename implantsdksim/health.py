from __future__ import annotations

from dataclasses import asdict, dataclass
from time import time

from implantsdksim.domain.models import DeviceState
from implantsdksim.protocol.payloads import ConnectionState, RecorderState


@dataclass(frozen=True)
class HealthReport:
    status: str
    uptime_s: float
    connection_state: str
    recorder_state: str
    battery_level: int
    active_faults: tuple[str, ...]
    handled_packets: int
    dropped_responses: int
    cache_entries: int

    def as_dict(self) -> dict:
        return asdict(self)


def build_health_report(state: DeviceState, cache_entries: int = 0) -> HealthReport:
    if state.connection_state in {ConnectionState.OFFLINE, ConnectionState.FAULTED}:
        status = "unhealthy"
    elif state.connection_state is ConnectionState.DEGRADED or state.battery_level < 20:
        status = "degraded"
    elif state.recorder_state is RecorderState.FAULTED:
        status = "unhealthy"
    else:
        status = "healthy"

    return HealthReport(
        status=status,
        uptime_s=round(time() - state.boot_time, 3),
        connection_state=state.connection_state.value,
        recorder_state=state.recorder_state.value,
        battery_level=state.battery_level,
        active_faults=tuple(state.active_faults),
        handled_packets=state.handled_packets,
        dropped_responses=state.dropped_responses,
        cache_entries=cache_entries,
    )
