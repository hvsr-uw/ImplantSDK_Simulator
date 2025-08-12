# Architecture Overview

ImplantSDKSim is built around raw packet boundaries. The simulator core receives bytes and returns bytes. Scenario loading, CLI handling, assertions, persistence, and diagnostics sit outside that boundary.

## Main Layers

Protocol layer: `implantsdksim.protocol`

Owns packet definitions, binary encoding, binary decoding, checksum validation, payload helpers, and sequence generation. It raises typed protocol errors for malformed input.

Domain layer: `implantsdksim.domain`

Defines device state, trace records, scenario models, and command objects. These models provide shared vocabulary without coupling the CLI to simulator internals.

Simulator layer: `implantsdksim.simulator`

Implements the local simulator state machine. It handles connection state, charger state, recorder state, low-battery degraded behavior, faulted behavior, offline drops, and response caching.

Transport layer: `implantsdksim.transport`

Defines the integration boundary: `exchange(request: bytes) -> list[bytes]`. The memory transport supports local runs; scripted fakes support unit tests; replay-style boundaries support captured response flows.

Harness layer: `implantsdksim.harness`

Provides the SDK-style client, retry/backoff policy, scenario loader, scenario validation, and scenario runner.

Repository layer: `implantsdksim.repository`

Provides trace persistence through an interface. The included stores cover in-memory traces and JSONL output.

Configuration layer: `implantsdksim.config`

Loads and validates runtime configuration. It supports JSON config files and targeted environment overrides for CI.

Diagnostics and health: `implantsdksim.diagnostics`, `implantsdksim.health`

Provide operational summaries for simulator health and packet traces.

## Why The Boundaries Matter

The boundaries allow the project to evolve cleanly:

- Swap memory transport for TCP or serial without changing protocol parsing.
- Add packet types without rewriting the scenario runner.
- Persist traces to a different backend without touching simulator behavior.
- Test retry behavior with scripted transports.
- Validate scenario data before command execution.

## Design Decisions

Raw bytes at the simulator boundary:

The codec is exercised during normal scenario runs. The client and simulator communicate through the same packet representation used by transport implementations.

JSON payloads inside binary frames:

The frame stays binary and testable. Payloads stay readable in scenarios and reports.

Idempotent retry cache:

Retries reuse sequence IDs. The simulator caches responses so repeated sequence IDs replay previous results instead of applying side effects multiple times.

Cross-language protocol artifacts:

The C parser and Rust crate validate the packet frame outside Python. They give reviewers concrete cross-language boundaries to inspect and create a path toward differential parser tests.

Standard-library runtime:

Runtime code uses the Python standard library. The project stays easy to run in development, CI, and constrained environments.

## Tradeoffs

The included runtime transport is memory-based. That fits deterministic CI and local development. TCP, serial, and recorded-trace transports fit naturally behind the same `exchange` contract.

The checksum is simple. It provides a clear corruption signal for parser and retry tests.

Scenario files use JSON. JSON keeps runtime dependencies minimal and works well with CI artifacts, at the cost of comments and a richer DSL.
