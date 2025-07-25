from __future__ import annotations

from implantsdksim.simulator.device import ImplantSimulator
from implantsdksim.simulator.faults import FaultKind


class MemoryTransport:
    def __init__(self, simulator: ImplantSimulator) -> None:
        self.simulator = simulator
        self.next_fault: FaultKind | None = None

    def inject_next(self, fault: FaultKind | None) -> None:
        self.next_fault = fault

    def exchange(self, request: bytes) -> list[bytes]:
        fault = self.next_fault
        self.next_fault = None
        return self.simulator.handle_bytes(request, fault=fault)
