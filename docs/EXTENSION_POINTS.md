# Extension Points

ImplantSDKSim is organized so new behavior has an obvious place to live. This guide covers common changes.

## Add A Packet Type

Edit:

- `implantsdksim/protocol/packet.py`

Add the enum value to `PacketType`. If the packet needs structured payload data, add a dataclass or helper in `implantsdksim/protocol/payloads.py`.

Then add tests in `tests/test_protocol.py` or a simulator-focused test if the packet changes device state.

## Add A Device Command

Edit:

- `implantsdksim/domain/commands.py`
- `implantsdksim/harness/validation.py`
- `implantsdksim/simulator/device.py`

The command model maps scenario actions to packet types. Validation rejects bad payloads before the runner executes the scenario. The simulator owns the state transition.

## Add A Fault Mode

Edit:

- `implantsdksim/simulator/faults.py`

Faults operate on already-encoded responses. This keeps fault injection separate from normal simulator behavior.

Useful fault candidates:

- delayed response
- reordered response
- payload length mismatch
- stale sequence ID
- corrupted JSON payload

Add a scenario that demonstrates the fault and a test that verifies expected retry or rejection behavior.

## Add A Transport

Edit:

- `implantsdksim/transport/`

Implement the `exchange(request: bytes) -> list[bytes]` contract. The simulator and client should continue to work through raw bytes.

Useful transports:

- TCP socket transport.
- Serial transport.
- Recorded trace replay transport.
- Latency-injecting wrapper transport.

The transport boundary is byte-oriented by design.

## Add A Trace Store

Edit:

- `implantsdksim/repository/`

Implement the `TraceStore` protocol with `append` and `all`. Current stores cover in-memory and JSONL behavior.

Useful stores:

- SQLite for local indexed inspection.
- Compressed JSONL for long runs.
- CI artifact writer.
- Metrics bridge for long-running harness sessions.

## Add Health Checks

Edit:

- `implantsdksim/health.py`
- `implantsdksim/simulator/device.py`

Health should be derived from `DeviceState`. Derived health avoids drift between simulator behavior and operational reporting.

## Add Scenario Fields

Edit:

- `implantsdksim/domain/models.py`
- `implantsdksim/harness/scenario.py`
- `implantsdksim/harness/validation.py`
- `implantsdksim/harness/runner.py`

Scenario validation should stay strict. Bad scenario data should fail before packets are sent.

Useful future fields:

- per-step timeout
- expected payload fields
- expected retry count
- expected health status
- labels/tags for CI selection

## Add Parser Hardening

Edit:

- `implantsdksim/protocol/codec.py`
- `c_parser/packet_parser.c`
- `rust_protocol/src/codec.rs`
- `tests/`

Keep Python, C, and Rust parser behavior aligned. A strong next addition is a golden packet fixture suite consumed by all parser implementations.

## Ownership Rule

Add behavior at the layer that owns it:

- Frame bytes belong in `protocol`.
- Device state belongs in `simulator`.
- Scenario syntax belongs in `harness`.
- Persistence belongs in `repository`.
- Runtime knobs belong in `config`.
- External I/O belongs in `transport`.

That boundary discipline keeps the project reviewable as it grows.
