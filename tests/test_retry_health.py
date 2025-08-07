from implantsdksim.harness.backoff import RetryPolicy
from implantsdksim.harness.client import ImplantSdkClient
from implantsdksim.protocol.codec import corrupt_checksum, encode_packet
from implantsdksim.protocol.packet import Packet, PacketType
from implantsdksim.protocol.payloads import ConnectionState
from implantsdksim.simulator.device import ImplantSimulator
from implantsdksim.transport.fakes import ScriptedTransport


def test_retry_policy_caps_exponential_backoff():
    policy = RetryPolicy(max_attempts=5, initial_delay_s=0.1, backoff_multiplier=3.0, max_delay_s=0.25)

    assert policy.delay_for_attempt(1) == 0.1
    assert policy.delay_for_attempt(2) == 0.25
    assert policy.delay_for_attempt(5) == 0.0


def test_client_retries_malformed_response_using_transport_fake():
    bad = corrupt_checksum(encode_packet(Packet(PacketType.STATUS_RESPONSE, 1)))
    good = encode_packet(Packet(PacketType.STATUS_RESPONSE, 1, b"{}"))
    transport = ScriptedTransport([[bad], [good]])
    client = ImplantSdkClient(transport, retry_policy=RetryPolicy(max_attempts=2))

    response = client.status()

    assert response.ok
    assert response.attempts == 2
    assert response.errors == ("bad_checksum",)
    assert len(transport.requests) == 2


def test_health_report_marks_offline_device_unhealthy():
    simulator = ImplantSimulator()
    simulator.state.connection_state = ConnectionState.OFFLINE

    report = simulator.health()

    assert report.status == "unhealthy"
    assert report.connection_state == "offline"
