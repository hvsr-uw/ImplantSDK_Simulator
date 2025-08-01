from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from implantsdksim.domain.models import Scenario
from implantsdksim.harness.client import ImplantSdkClient
from implantsdksim.harness.validation import ScenarioValidationError, validate_step
from implantsdksim.simulator.faults import FaultKind
from implantsdksim.transport.memory import MemoryTransport

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StepResult:
    index: int
    action: str
    passed: bool
    attempts: int
    observed: str
    expected: str | None
    errors: tuple[str, ...] = ()
    payload: dict = field(default_factory=dict)
    elapsed_s: float = 0.0


@dataclass(frozen=True)
class ScenarioReport:
    name: str
    passed: bool
    results: list[StepResult]

    def to_json(self) -> str:
        return json.dumps(
            {
                "name": self.name,
                "passed": self.passed,
                "results": [result.__dict__ for result in self.results],
            },
            indent=2,
            sort_keys=True,
        )


class ScenarioRunner:
    """Executes validated scenario steps through the SDK client boundary."""

    def __init__(self, client: ImplantSdkClient, transport: MemoryTransport) -> None:
        self.client = client
        self.transport = transport

    def run(self, scenario: Scenario) -> ScenarioReport:
        results: list[StepResult] = []
        for index, step in enumerate(scenario.steps, start=1):
            try:
                command = validate_step(step.action, step.payload, step.fault, step.expect)
                if step.fault:
                    self.transport.inject_next(FaultKind(step.fault))
                response = self.client.execute(command)
                observed = response.packet.packet_type.name if response.packet else "NO_RESPONSE"
                expected = step.expect
                passed = expected is None or observed == expected
                errors = response.errors
            except (ScenarioValidationError, ValueError, KeyError) as exc:
                response = None
                observed = "VALIDATION_ERROR"
                expected = step.expect
                passed = False
                errors = (str(exc),)
            payload = {}
            if response is not None and response.packet is not None and response.packet.payload:
                try:
                    payload = response.payload_json()
                except ValueError:
                    payload = {"_decode_error": "payload was not JSON"}
            logger.info("scenario step %s %s observed=%s passed=%s", index, step.action, observed, passed)
            attempts = response.attempts if response is not None else 0
            elapsed_s = response.elapsed_s if response is not None else 0.0
            results.append(StepResult(index, step.action, passed, attempts, observed, expected, errors, payload, elapsed_s))
        return ScenarioReport(scenario.name, all(result.passed for result in results), results)
