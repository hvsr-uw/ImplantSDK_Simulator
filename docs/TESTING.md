# Testing

The test suite targets behavior that matters at the SDK boundary: packet parsing, state transitions, retry behavior, validation, and health reporting.

Run the suite:

```bash
uv run --with pytest pytest
```

or with a local Python environment:

```bash
python -m pytest
```

Expected result:

```text
14 passed
```

Run the Rust protocol tests when `cargo` is available:

```bash
cd rust_protocol
cargo test
```

## Coverage

Protocol tests:

- Binary packet round trip.
- Checksum rejection.
- Unknown packet type rejection.

Rust protocol tests:

- Known-frame encoding for `HELLO`.
- Packet round trip with payload.
- Bad checksum rejection.
- Unknown packet type rejection.
- Truncated frame rejection.
- Length mismatch rejection.

Simulator tests:

- Recording is blocked while charging.
- Low battery produces degraded status.
- Duplicate retry sequence IDs replay cached responses.

Runner tests:

- A scenario recovers after a malformed response.
- Retry errors appear in the step result.
- Malformed injected responses appear in traces.

Configuration and validation tests:

- Config files load correctly.
- Environment overrides work.
- Invalid retry policies are rejected.
- Invalid scenario payloads fail validation before execution.

Retry and health tests:

- Exponential backoff is capped.
- Client retry behavior is tested with `ScriptedTransport`.
- Offline health reports are unhealthy.

## Test Fakes

`implantsdksim.transport.fakes.ScriptedTransport` lets tests provide exact response batches without constructing a simulator. It is used for host-client retry and parser failure behavior.

The fake records raw requests, so tests can assert that retries sent another packet.

## Scenario Smoke Tests

The sample scenarios are executable examples:

```bash
uv run implantsim run scenarios/normal_startup.json
uv run implantsim run scenarios/fault_injection_retry.json
uv run implantsim run scenarios/degraded_low_battery.json --config config.example.json
```

These commands exercise the CLI, config layer, scenario loader, runner, client, simulator, protocol, and diagnostics together.

## Next Test Additions

High-value additions:

- Differential tests comparing Python decoder results with `c_parser` and `rust_protocol`.
- Property-based fuzzing for arbitrary packet bytes.
- Long-running deterministic packet-loss scenarios.
- Socket transport integration tests once a TCP transport is added.
- Golden trace fixtures for protocol compatibility.

The current suite covers the core behavior and keeps test feedback fast.
