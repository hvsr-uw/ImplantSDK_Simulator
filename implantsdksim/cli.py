from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from implantsdksim.config import load_config
from implantsdksim.diagnostics import summarize_trace
from implantsdksim.domain.models import DeviceState
from implantsdksim.harness.backoff import RetryPolicy
from implantsdksim.harness.client import ImplantSdkClient
from implantsdksim.harness.runner import ScenarioRunner
from implantsdksim.harness.scenario import load_scenario
from implantsdksim.repository.trace_store import InMemoryTraceStore, JsonlTraceStore
from implantsdksim.simulator.device import ImplantSimulator
from implantsdksim.simulator.faults import FaultInjector
from implantsdksim.transport.memory import MemoryTransport


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Implant SDK simulator and packet regression harness")
    parser.add_argument("--verbose", action="store_true", help="enable diagnostic logging")
    subcommands = parser.add_subparsers(dest="command", required=True)

    run = subcommands.add_parser("run", help="run a scenario JSON file")
    run.add_argument("scenario", type=Path)
    run.add_argument("--config", type=Path, help="optional harness configuration JSON")
    run.add_argument("--trace-jsonl", type=Path, help="write packet trace records to JSONL")
    run.add_argument("--max-attempts", type=int, default=3)

    health = subcommands.add_parser("health", help="print simulator health from configuration")
    health.add_argument("--config", type=Path, help="optional harness configuration JSON")

    inspect = subcommands.add_parser("inspect-trace", help="summarize a JSONL trace file")
    inspect.add_argument("trace_jsonl", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    if args.command == "run":
        scenario = load_scenario(args.scenario)
        config = load_config(args.config)
        retry_config = config.retry
        if args.max_attempts != 3:
            retry_config = type(retry_config)(
                max_attempts=args.max_attempts,
                initial_delay_s=retry_config.initial_delay_s,
                backoff_multiplier=retry_config.backoff_multiplier,
                max_delay_s=retry_config.max_delay_s,
            )
        trace_path = args.trace_jsonl or config.trace_jsonl
        trace_store = JsonlTraceStore(trace_path, overwrite=True) if trace_path else InMemoryTraceStore()
        simulator_config = config.simulator
        state = DeviceState(
            battery_level=simulator_config.initial_battery_level,
            firmware_version=simulator_config.firmware_version,
            response_cache_size=simulator_config.response_cache_size,
        )
        simulator = ImplantSimulator(trace_store=trace_store, fault_injector=FaultInjector(seed=scenario.seed or simulator_config.seed), state=state)
        transport = MemoryTransport(simulator)
        client = ImplantSdkClient(transport, retry_policy=RetryPolicy.from_config(retry_config))
        report = ScenarioRunner(client, transport).run(scenario)
        print(report.to_json())
        if trace_path:
            print(f"trace: wrote {trace_path}")
        else:
            summary = summarize_trace(trace_store.all())
            print(f"trace: frames={summary.total_frames} malformed={summary.malformed_frames}")
        return 0 if report.passed else 1

    if args.command == "health":
        config = load_config(args.config)
        simulator_config = config.simulator
        state = DeviceState(
            battery_level=simulator_config.initial_battery_level,
            firmware_version=simulator_config.firmware_version,
            response_cache_size=simulator_config.response_cache_size,
        )
        simulator = ImplantSimulator(state=state, fault_injector=FaultInjector(seed=simulator_config.seed))
        print(json.dumps(simulator.health().as_dict(), indent=2, sort_keys=True))
        return 0

    if args.command == "inspect-trace":
        store = JsonlTraceStore(args.trace_jsonl)
        summary = summarize_trace(store.all())
        print(f"frames: {summary.total_frames}")
        print(f"malformed: {summary.malformed_frames}")
        print(f"packet_types: {summary.by_packet_type}")
        print(f"results: {summary.by_result}")
        return 0

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
