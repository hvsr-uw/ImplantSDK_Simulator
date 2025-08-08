from pathlib import Path

from implantsdksim.harness.client import ImplantSdkClient
from implantsdksim.harness.runner import ScenarioRunner
from implantsdksim.harness.scenario import load_scenario
from implantsdksim.repository.trace_store import InMemoryTraceStore
from implantsdksim.simulator.device import ImplantSimulator
from implantsdksim.simulator.faults import FaultInjector
from implantsdksim.transport.memory import MemoryTransport


def test_retry_scenario_recovers_after_bad_checksum():
    scenario = load_scenario(Path("scenarios/fault_injection_retry.json"))
    trace = InMemoryTraceStore()
    simulator = ImplantSimulator(trace_store=trace, fault_injector=FaultInjector(seed=scenario.seed))
    transport = MemoryTransport(simulator)
    client = ImplantSdkClient(transport, max_attempts=3)

    report = ScenarioRunner(client, transport).run(scenario)

    assert report.passed
    retry_step = report.results[1]
    assert retry_step.attempts == 2
    assert retry_step.errors == ("bad_checksum",)
    assert any(record.result == "injected_malformed" for record in trace.all())
