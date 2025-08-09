from implantsdksim.harness.client import ImplantSdkClient
from implantsdksim.protocol.codec import decode_packet, encode_packet
from implantsdksim.protocol.packet import Packet, PacketType
from implantsdksim.protocol.payloads import from_json_bytes
from implantsdksim.repository.trace_store import InMemoryTraceStore
from implantsdksim.simulator.device import ImplantSimulator
from implantsdksim.transport.memory import MemoryTransport


def make_client():
    trace = InMemoryTraceStore()
    simulator = ImplantSimulator(trace_store=trace)
    transport = MemoryTransport(simulator)
    return ImplantSdkClient(transport), trace


def test_start_recording_is_blocked_while_charging():
    client, _ = make_client()
    assert client.hello().ok
    assert client.charger_event("charging", 50).ok

    response = client.start_recording()

    assert response.packet.packet_type is PacketType.NACK
    assert response.payload_json()["code"] == "recording_blocked"


def test_low_battery_status_enters_degraded_state():
    client, _ = make_client()
    client.hello()
    client.charger_event("disconnected", 10)

    response = client.status()

    assert response.packet.packet_type is PacketType.STATUS_RESPONSE
    assert response.payload_json()["battery_level"] == 10
    assert response.payload_json()["connection_state"] == "degraded"


def test_duplicate_sequence_replays_cached_response_without_side_effects():
    trace = InMemoryTraceStore()
    simulator = ImplantSimulator(trace_store=trace)
    raw = encode_packet(Packet(PacketType.STATUS_REQUEST, 99))

    first = decode_packet(simulator.handle_bytes(raw)[0])
    second = decode_packet(simulator.handle_bytes(raw)[0])

    assert first.packet_type is PacketType.STATUS_RESPONSE
    assert second.packet_type is PacketType.STATUS_RESPONSE
    assert from_json_bytes(second.payload)["firmware_version"] == "sim-fw-2.4.1"
