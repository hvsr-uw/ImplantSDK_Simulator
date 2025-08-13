# Reviewer Guide

This guide is for reviewing the project quickly. Start with one scenario, run it, then follow the packet path through the layers.

## Start Here

Run:

```bash
uv run --with pytest pytest
uv run implantsim run scenarios/fault_injection_retry.json
uv run implantsim health --config config.example.json
```

The retry scenario is the best end-to-end check. It corrupts a response, surfaces a parser error, retries with the same sequence ID, and succeeds from the simulator response cache.

## Files To Read First

1. `implantsdksim/protocol/codec.py`

   Binary frame contract and typed protocol errors.

2. `rust_protocol/src/codec.rs` and `c_parser/packet_parser.c`

   Cross-language implementations of the same packet framing rules.

3. `implantsdksim/simulator/device.py`

   Device state machine, retry cache, offline/degraded/fault behavior, and health reporting.

4. `implantsdksim/harness/client.py`

   SDK-style client, retry behavior, response decoding, and error reporting.

5. `implantsdksim/harness/runner.py`

   Scenario execution and result generation.

6. `implantsdksim/harness/validation.py`

   Scenario validation before execution.

7. `tests/test_runner.py` and `tests/test_retry_health.py`

   High-signal behavior tests.

## What To Inspect

Architecture boundaries:

The simulator receives raw bytes, not Python command objects. Normal scenario runs exercise the codec.

Failure handling:

Malformed responses are captured as retry errors and trace records.

State modeling:

Recording is blocked during charging and low battery. Fault and offline states are modeled separately.

Determinism:

Scenarios carry seeds. Fault injection uses seeded randomness where randomness is needed.

Observability:

Scenario reports include attempts, elapsed time, observed packet type, expected packet type, decoded payload, and errors. JSONL traces preserve raw packet evidence.

Extension points:

Packet types, transports, trace stores, commands, validation rules, and fault modes each have a clear home.

## Commands For Review

Normal scenario:

```bash
uv run implantsim run scenarios/normal_startup.json
```

Malformed response recovery:

```bash
uv run implantsim run scenarios/fault_injection_retry.json
```

Config and degraded state:

```bash
uv run implantsim run scenarios/degraded_low_battery.json --config config.example.json
```

Trace file generation:

```bash
uv run implantsim run scenarios/fault_injection_retry.json --trace-jsonl artifacts/retry_trace.jsonl
uv run implantsim inspect-trace artifacts/retry_trace.jsonl
```

Health:

```bash
uv run implantsim health --config config.example.json
```

## Tradeoffs

Runtime code uses the Python standard library. That keeps local and CI execution straightforward; scenario files use JSON instead of a richer DSL.

The primary included transport is memory-based. That fits deterministic CI. TCP and serial transports can be added behind the same byte-level `exchange` contract.

Payloads are JSON inside a binary frame. Packet framing stays realistic while payloads remain readable in scenarios and reports.

The C parser and Rust crate validate the frame format across language boundaries. They are focused on packet parsing, while Python owns simulator and harness behavior.

## Strong Next Steps

- Differential tests across Python, C, and Rust parsers.
- TCP transport with integration tests.
- Golden packet corpus.
- Property-based fuzzing.
- Coverage report for packet types and fault modes.
- HTML trace viewer.
