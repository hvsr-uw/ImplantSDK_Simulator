from __future__ import annotations

import struct
from typing import Iterable

from implantsdksim.protocol.errors import DecodeErrorCode, ProtocolError
from implantsdksim.protocol.packet import FRAME_OVERHEAD, HEADER_SIZE, MAGIC, MAX_PAYLOAD_BYTES, Packet, PacketType


def checksum(data: Iterable[int]) -> int:
    return sum(data) & 0xFF


def encode_packet(packet: Packet) -> bytes:
    payload_len = len(packet.payload)
    header = struct.pack(
        ">BBBHH",
        MAGIC,
        packet.protocol_version,
        int(packet.packet_type),
        payload_len,
        packet.sequence_id,
    )
    body = header + packet.payload
    return body + bytes([checksum(body)])


def decode_packet(raw: bytes) -> Packet:
    if not raw:
        raise ProtocolError(DecodeErrorCode.EMPTY, "packet has no bytes", raw)
    if len(raw) < FRAME_OVERHEAD:
        raise ProtocolError(DecodeErrorCode.TRUNCATED, "packet shorter than header", raw)
    if raw[0] != MAGIC:
        raise ProtocolError(DecodeErrorCode.BAD_MAGIC, f"expected magic 0x{MAGIC:02x}", raw)

    protocol_version, packet_type_raw = raw[1], raw[2]
    payload_len = struct.unpack(">H", raw[3:5])[0]
    sequence_id = struct.unpack(">H", raw[5:7])[0]
    expected_len = FRAME_OVERHEAD + payload_len
    if payload_len > MAX_PAYLOAD_BYTES:
        raise ProtocolError(DecodeErrorCode.BAD_PAYLOAD, "payload length exceeds maximum", raw)
    if len(raw) != expected_len:
        raise ProtocolError(
            DecodeErrorCode.LENGTH_MISMATCH,
            f"expected {expected_len} bytes, received {len(raw)}",
            raw,
        )
    if checksum(raw[:-1]) != raw[-1]:
        raise ProtocolError(DecodeErrorCode.BAD_CHECKSUM, "checksum does not match packet bytes", raw)

    try:
        packet_type = PacketType(packet_type_raw)
    except ValueError as exc:
        raise ProtocolError(DecodeErrorCode.UNKNOWN_TYPE, f"unknown packet type 0x{packet_type_raw:02x}", raw) from exc

    return Packet(
        packet_type=packet_type,
        sequence_id=sequence_id,
        protocol_version=protocol_version,
        payload=raw[7:-1],
    )


def corrupt_checksum(raw: bytes) -> bytes:
    if not raw:
        return raw
    return raw[:-1] + bytes([(raw[-1] + 1) & 0xFF])
