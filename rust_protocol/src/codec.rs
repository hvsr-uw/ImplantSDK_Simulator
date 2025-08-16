use crate::error::{DecodeError, DecodeErrorCode};
use crate::packet::{Packet, PacketType, FRAME_OVERHEAD, MAGIC, MAX_PAYLOAD_BYTES};

pub fn checksum(data: &[u8]) -> u8 {
    data.iter().fold(0u8, |sum, byte| sum.wrapping_add(*byte))
}

pub fn encode_packet(packet: &Packet) -> Vec<u8> {
    let payload_len = packet.payload.len() as u16;
    let mut raw = Vec::with_capacity(FRAME_OVERHEAD + packet.payload.len());
    raw.push(MAGIC);
    raw.push(packet.protocol_version);
    raw.push(packet.packet_type.into());
    raw.extend_from_slice(&payload_len.to_be_bytes());
    raw.extend_from_slice(&packet.sequence_id.to_be_bytes());
    raw.extend_from_slice(&packet.payload);
    raw.push(checksum(&raw));
    raw
}

pub fn decode_packet(raw: &[u8]) -> Result<Packet, DecodeError> {
    if raw.is_empty() {
        return Err(DecodeError::new(DecodeErrorCode::Empty, "packet has no bytes"));
    }
    if raw.len() < FRAME_OVERHEAD {
        return Err(DecodeError::new(
            DecodeErrorCode::Truncated,
            "packet shorter than header",
        ));
    }
    if raw[0] != MAGIC {
        return Err(DecodeError::new(
            DecodeErrorCode::BadMagic,
            format!("expected magic 0x{MAGIC:02x}"),
        ));
    }

    let protocol_version = raw[1];
    let packet_type_raw = raw[2];
    let payload_len = u16::from_be_bytes([raw[3], raw[4]]) as usize;
    let sequence_id = u16::from_be_bytes([raw[5], raw[6]]);
    let expected_len = FRAME_OVERHEAD + payload_len;

    if payload_len > MAX_PAYLOAD_BYTES {
        return Err(DecodeError::new(
            DecodeErrorCode::BadPayload,
            "payload length exceeds maximum",
        ));
    }
    if raw.len() != expected_len {
        return Err(DecodeError::new(
            DecodeErrorCode::LengthMismatch,
            format!("expected {expected_len} bytes, received {}", raw.len()),
        ));
    }
    if checksum(&raw[..raw.len() - 1]) != raw[raw.len() - 1] {
        return Err(DecodeError::new(
            DecodeErrorCode::BadChecksum,
            "checksum does not match packet bytes",
        ));
    }

    let packet_type = PacketType::try_from(packet_type_raw).map_err(|unknown| {
        DecodeError::new(
            DecodeErrorCode::UnknownType,
            format!("unknown packet type 0x{unknown:02x}"),
        )
    })?;

    Ok(Packet {
        packet_type,
        sequence_id,
        protocol_version,
        payload: raw[7..raw.len() - 1].to_vec(),
    })
}

pub fn corrupt_checksum(raw: &[u8]) -> Vec<u8> {
    if raw.is_empty() {
        return Vec::new();
    }
    let mut corrupted = raw.to_vec();
    let last = corrupted.len() - 1;
    corrupted[last] = corrupted[last].wrapping_add(1);
    corrupted
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn encodes_known_hello_frame() {
        let packet = Packet::new(PacketType::Hello, 1, Vec::new()).unwrap();

        assert_eq!(encode_packet(&packet), vec![0xA5, 0x01, 0x01, 0x00, 0x00, 0x00, 0x01, 0xA8]);
    }

    #[test]
    fn decodes_packet_with_payload() {
        let packet = Packet::new(PacketType::DataChunk, 42, b"neural-samples".to_vec()).unwrap();

        let decoded = decode_packet(&encode_packet(&packet)).unwrap();

        assert_eq!(decoded, packet);
    }
}
