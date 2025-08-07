import pytest

from implantsdksim.protocol.codec import corrupt_checksum, decode_packet, encode_packet
from implantsdksim.protocol.errors import DecodeErrorCode, ProtocolError
from implantsdksim.protocol.packet import Packet, PacketType


def test_packet_round_trip_with_binary_payload():
    packet = Packet(PacketType.DATA_CHUNK, 42, b"\x00\x01neural-samples")

    decoded = decode_packet(encode_packet(packet))

    assert decoded == packet


def test_decoder_rejects_bad_checksum():
    raw = corrupt_checksum(encode_packet(Packet(PacketType.HELLO, 1)))

    with pytest.raises(ProtocolError) as exc:
        decode_packet(raw)

    assert exc.value.code is DecodeErrorCode.BAD_CHECKSUM


def test_decoder_rejects_unknown_type_after_checksum_passes():
    raw = bytearray(encode_packet(Packet(PacketType.HELLO, 1)))
    raw[2] = 0xFE
    raw[-1] = sum(raw[:-1]) & 0xFF

    with pytest.raises(ProtocolError) as exc:
        decode_packet(bytes(raw))

    assert exc.value.code is DecodeErrorCode.UNKNOWN_TYPE
