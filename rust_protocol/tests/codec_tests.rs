use implantsdk_protocol::{
    corrupt_checksum, decode_packet, encode_packet, DecodeErrorCode, Packet, PacketType,
};

#[test]
fn rejects_bad_checksum() {
    let packet = Packet::new(PacketType::Hello, 1, Vec::new()).unwrap();
    let raw = corrupt_checksum(&encode_packet(&packet));

    let error = decode_packet(&raw).unwrap_err();

    assert_eq!(error.code, DecodeErrorCode::BadChecksum);
}

#[test]
fn rejects_unknown_packet_type_after_checksum_passes() {
    let packet = Packet::new(PacketType::Hello, 1, Vec::new()).unwrap();
    let mut raw = encode_packet(&packet);
    raw[2] = 0xFE;
    let checksum = raw[..raw.len() - 1]
        .iter()
        .fold(0u8, |sum, byte| sum.wrapping_add(*byte));
    let last = raw.len() - 1;
    raw[last] = checksum;

    let error = decode_packet(&raw).unwrap_err();

    assert_eq!(error.code, DecodeErrorCode::UnknownType);
}

#[test]
fn rejects_truncated_frame() {
    let error = decode_packet(&[0xA5, 0x01]).unwrap_err();

    assert_eq!(error.code, DecodeErrorCode::Truncated);
}

#[test]
fn rejects_length_mismatch() {
    let packet = Packet::new(PacketType::StatusResponse, 7, b"{}".to_vec()).unwrap();
    let mut raw = encode_packet(&packet);
    raw.pop();

    let error = decode_packet(&raw).unwrap_err();

    assert_eq!(error.code, DecodeErrorCode::LengthMismatch);
}
