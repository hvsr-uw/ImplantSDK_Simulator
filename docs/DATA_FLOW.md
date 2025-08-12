# Data Flow

This document follows a packet from scenario input through the local simulator and back into the scenario report.

## Scenario Execution Flow

```text
scenario JSON
  -> scenario loader
  -> scenario validation
  -> DeviceCommand
  -> SDK client
  -> protocol encoder
  -> transport.exchange(raw bytes)
  -> simulator.handle_bytes(raw bytes)
  -> protocol decoder
  -> device state machine
  -> fault injector
  -> transport response bytes
  -> SDK client decoder
  -> retry/backoff when needed
  -> StepResult
  -> ScenarioReport
```

## Normal Request

1. The runner reads a step such as `{"action": "status", "expect": "STATUS_RESPONSE"}`.
2. Validation confirms that the action and expected packet are known.
3. The action becomes a `DeviceCommand`.
4. The SDK client maps the command to `PacketType.STATUS_REQUEST`.
5. The packet is encoded with magic, version, type, length, sequence ID, payload, and checksum.
6. The memory transport passes the raw frame to the simulator.
7. The simulator decodes and validates the frame.
8. The simulator reads device state and encodes a `STATUS_RESPONSE`.
9. The response is traced and returned.
10. The client decodes the response.
11. The runner records attempts, elapsed time, payload, observed type, and pass/fail status.

## Malformed Response Flow

In a fault-injection scenario, the simulator first creates a valid response. The `FaultInjector` then modifies that response at the transport boundary.

Example with `bad_checksum`:

1. Client sends `STATUS_REQUEST`.
2. Simulator builds a valid `STATUS_RESPONSE`.
3. Fault injector changes the checksum byte.
4. Client decoder rejects the response with `bad_checksum`.
5. Client retries the same sequence ID.
6. Simulator finds the cached response and replays it.
7. Client receives a valid response and the step passes with `attempts = 2`.

## State Transition Flow

Commands that update simulator state:

- `hello` moves the device into connected state when allowed.
- `charger_event` updates charger state and battery level.
- `start_recording` enters recording when state rules allow it.
- `fault` marks connection and recorder state as faulted.
- `clear_faults` clears active faults and returns to connected idle state.

State rules live in `ImplantSimulator` and `DeviceState`. The runner executes scenarios; it does not mutate device state directly.

## Trace Flow

Trace records are written through the `TraceStore` boundary. The simulator can write to memory or JSONL through the same interface.

Each trace record includes:

- timestamp
- direction
- raw bytes as hex
- packet type
- sequence ID
- result
- detail

These fields support packet-level debugging for parser failures, retry behavior, and state transitions.

## Configuration Flow

Configuration is loaded before simulator construction:

1. Optional JSON config file is read.
2. Environment overrides are applied.
3. Retry and simulator config objects validate values.
4. The CLI builds `DeviceState`, `FaultInjector`, `RetryPolicy`, trace store, transport, client, and runner.

Runtime knobs stay outside protocol and simulator internals.
