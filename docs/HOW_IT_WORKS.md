# How It Works

ImplantSDKSim runs an SDK-style client against a local simulator. The client sends binary frames. The simulator decodes each frame, applies device-state rules, optionally injects a fault, and returns binary frames. The harness records each step and compares the observed packet with the scenario expectation.

## Execution Path

1. A scenario JSON file describes actions and expected packet responses.
2. The CLI loads validated configuration and scenario data.
3. The harness creates the client, transport, local simulator, fault injector, and trace store.
4. The client converts each command into a binary packet.
5. The memory transport passes raw bytes into the simulator.
6. The simulator decodes the packet, updates state, and builds a response.
7. The client decodes the response and retries when the response is missing or malformed.
8. The runner emits a structured report and optional JSONL packet trace.

## Packet Format

All multibyte fields are big-endian.

| Field | Size | Purpose |
| --- | ---: | --- |
| magic | 1 byte | frame marker, currently `0xA5` |
| protocol_version | 1 byte | protocol version |
| packet_type | 1 byte | command, event, ACK, NACK, etc. |
| payload_len | 2 bytes | payload byte count |
| sequence_id | 2 bytes | host-generated request identifier |
| payload | variable | JSON or binary payload |
| checksum | 1 byte | additive checksum over previous bytes |

The binary frame exercises parser and corruption paths. JSON payloads keep scenarios readable.

## Commands And Actions

Scenario actions are validated before execution and converted into `DeviceCommand` objects. This keeps scenario strings at the edge of the system and gives the SDK client a typed command boundary.

Supported actions:

- `hello`
- `status`
- `start_recording`
- `stop_recording`
- `charger_event`
- `fault`
- `clear_faults`
- `ping`
- `send`

The `send` action is available for packet-type-specific tests.

## Retry Behavior

The SDK client uses a `RetryPolicy` with max attempts, initial delay, multiplier, and max delay. If a response is dropped, corrupted, truncated, or undecodable, the client retries the same request with the same sequence ID.

The simulator caches responses by sequence ID. A repeated sequence ID returns the cached response, which makes retries idempotent.

## Fault Injection

Fault injection runs after the simulator creates a valid response. The simulator state machine remains deterministic; the response can then be damaged at the transport boundary.

Supported faults:

- `drop_response`
- `bad_checksum`
- `truncate`
- `unknown_type`
- `duplicate_response`

## Health Reporting

The health layer reports:

- overall status: healthy, degraded, or unhealthy
- uptime
- connection state
- recorder state
- battery level
- active faults
- handled packet count
- dropped response count
- response cache size

Run:

```bash
uv run implantsim health --config config.example.json
```

## Diagnostics

The harness can write JSONL trace records. Each record captures direction, raw bytes, decoded packet type, sequence ID, result, and detail. This gives enough context to debug parser failures, retry behavior, and state transitions from a saved run.

Trace summaries:

```bash
uv run implantsim inspect-trace artifacts/retry_trace.jsonl
```
