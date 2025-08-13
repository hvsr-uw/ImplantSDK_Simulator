# Use Cases

ImplantSDKSim is for engineers who need repeatable feedback on host-side SDK behavior. It provides a local simulator and deterministic data source for protocol work, parser validation, retry behavior, and state-driven SDK tests.

## Primary Users

SDK engineers use the harness to verify packet parsing, command handling, retry behavior, and failure recovery.

QA engineers use scenarios to turn protocol edge cases into repeatable regression tests.

Firmware engineers use the packet format plus C and Rust protocol artifacts to check compatibility expectations at the byte level.

Reviewers use the CLI, tests, and docs to inspect design quality and implementation boundaries.

## Core Use Cases

SDK regression testing:

Run repeatable scenarios whenever packet handling changes. A scenario confirms that a known command sequence still produces the expected responses and state transitions.

Malformed packet validation:

Inject corrupted checksums, truncated responses, unknown packet types, dropped responses, or duplicated responses. Parser failures are surfaced as explicit retry errors and trace records.

Retry behavior validation:

Force a response failure and verify that the host client retries with the same sequence ID. The local simulator caches responses by sequence ID, so retries replay prior responses instead of duplicating side effects.

Device-state testing:

Model charging, recording, low battery, degraded connection, faulted state, and offline behavior. SDK code can verify that command behavior respects current device state.

CI protocol coverage:

Run scenarios in a build pipeline and emit structured JSON reports or JSONL packet traces. A failing run includes packet type, attempt count, parser error, payload, and trace summary.

Reviewer walkthrough:

Run the retry scenario and health command:

```bash
uv run implantsim run scenarios/fault_injection_retry.json
uv run implantsim health --config config.example.json
```

## Scope

The project is SDK and protocol test infrastructure. Domain names such as implant, recorder, charger, and neural samples describe the simulated communication model used by the harness.

## Engineering Signals

A reviewer should see:

- Boundary-driven architecture.
- Deterministic simulation.
- Typed command and configuration models.
- Fault injection.
- Retry and recovery behavior.
- Trace persistence.
- Health reporting.
- Cross-language packet parsing through the C parser and Rust codec.
- Tests around parser errors, state transitions, and retry behavior.
