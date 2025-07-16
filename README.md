# ImplantSDKSim

ImplantSDKSim is a deterministic brain-interface SDK simulator and packet regression harness. It gives host-side SDK code a local simulator for exercising binary packet framing, retries, malformed responses, charger transitions, recorder events, degraded battery states, packet tracing, configuration, health reporting, and scenario-based regression tests.

The project is scoped as SDK and protocol test infrastructure. It runs locally, uses deterministic scenario data, and focuses on parser behavior, state transitions, and failure recovery.

## Why It Exists

SDK teams need repeatable communication tests before hardware and firmware are stable. ImplantSDKSim moves packet-level and state-machine validation into a fast harness that can run during development and in CI.

The project is organized like an engineering tool: binary protocol codec, stateful local simulator, transport boundary, retry policy, scenario validation, trace persistence, diagnostics, and C/Rust protocol artifacts for cross-language review.

## What It Covers

- Host-to-device packet exchange over a binary frame format.
- Device connection states: disconnected, connected, degraded, offline, and faulted.
- Recorder lifecycle: idle, recording, blocked transitions, and faulted state.
- Charger transitions that interrupt or block recording.
- Low-battery degraded behavior.
- Malformed packets and malformed responses.
- Retry recovery with deterministic sequence IDs.
- Idempotent response replay for duplicate retry sequences.
- JSONL packet traces for debugging and review.

## Project Layout

```text
implantsdksim/
  config.py              validated runtime configuration
  diagnostics.py         trace summary helpers
  health.py              simulator health/status reporting
  domain/                device state, commands, scenario models
  protocol/              packet types, codec, payloads, sequence IDs
  simulator/             local simulator and fault injection
  transport/             transport contracts, memory transport, test fakes
  harness/               SDK-style client, backoff, scenario runner, validation
  repository/            trace persistence boundary

scenarios/               deterministic scenario data
tests/                   unit and integration-style tests
c_parser/                C packet parser for cross-language review
rust_protocol/           Rust packet codec for protocol validation
docs/                    documentation suite
```

## Quick Start

Runtime code uses the Python standard library. Tests use `pytest`.

With Python:

```bash
python -m pytest
python -m implantsdksim.cli run scenarios/normal_startup.json
python -m implantsdksim.cli run scenarios/fault_injection_retry.json --trace-jsonl artifacts/retry_trace.jsonl --verbose
python -m implantsdksim.cli health --config config.example.json
python -m implantsdksim.cli inspect-trace artifacts/retry_trace.jsonl
```

With `uv`:

```bash
uv run --with pytest pytest
uv run implantsim run scenarios/normal_startup.json
uv run implantsim run scenarios/degraded_low_battery.json --config config.example.json
uv run implantsim health --config config.example.json
```

Rust protocol tests, when Rust tooling is installed:

```bash
cd rust_protocol
cargo test
```

## Example Scenario

```json
{
  "name": "retry_after_malformed_response",
  "seed": 11,
  "steps": [
    {"action": "hello", "expect": "HELLO_ACK"},
    {"action": "status", "fault": "bad_checksum", "expect": "STATUS_RESPONSE"},
    {"action": "charger_event", "payload": {"charger_state": "charging", "battery_level": 41}, "expect": "ACK"},
    {"action": "start_recording", "expect": "NACK"}
  ]
}
```

This scenario verifies recovery from a corrupted response, charger-state handling, and rejection of recording while charging.

## Configuration

`config.example.json` defines runtime knobs:

- Retry policy: max attempts, initial delay, multiplier, and delay cap.
- Simulator seed, firmware version, initial battery level, and response cache size.
- Optional JSONL trace destination.

Environment overrides for CI:

- `IMPLANTSIM_MAX_ATTEMPTS`
- `IMPLANTSIM_INITIAL_DELAY_S`
- `IMPLANTSIM_SEED`

## Documentation

- [Use Cases](docs/USE_CASES.md)
- [How It Works](docs/HOW_IT_WORKS.md)
- [Architecture Overview](docs/ARCHITECTURE_OVERVIEW.md)
- [Data Flow](docs/DATA_FLOW.md)
- [Testing](docs/TESTING.md)
- [Reviewer Guide](docs/REVIEWER_GUIDE.md)
- [Extension Points](docs/EXTENSION_POINTS.md)
- [Safety Scope](docs/safety-scope.md)

## Design Tradeoffs

Scenario files use JSON to keep the runner dependency-free and easy to execute in CI. Payloads are JSON for readability; the outer frame remains binary so parser, checksum, and retry paths stay realistic.

The transport layer is abstract. The current implementation uses memory transport and replay/test boundaries, while the simulator core only accepts and returns raw bytes. TCP, serial, or recorded-trace playback can be added without rewriting the protocol or state machine.

The checksum is intentionally simple. Its job is to make corruption handling, parser rejection, and retry behavior concrete and testable.

## Verification

The suite covers packet decoding, malformed input, simulator state transitions, retry recovery, configuration validation, scenario validation, health reporting, and test fake behavior.

```bash
uv run --with pytest pytest
```

Expected result:

```text
14 passed
```

The Rust crate has its own `cargo test` suite for the byte-level codec.
