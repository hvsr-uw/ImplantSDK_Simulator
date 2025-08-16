pub const MAGIC: u8 = 0xA5;
pub const HEADER_SIZE: usize = 7;
pub const FRAME_OVERHEAD: usize = HEADER_SIZE + 1;
pub const MAX_PAYLOAD_BYTES: usize = 4096;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub enum PacketType {
    Hello = 0x01,
    HelloAck = 0x02,
    StatusRequest = 0x03,
    StatusResponse = 0x04,
    StartRecording = 0x05,
    StopRecording = 0x06,
    RecorderEvent = 0x07,
    ChargerEvent = 0x08,
    Ack = 0x09,
    Nack = 0x0A,
    Fault = 0x0B,
    DataChunk = 0x0C,
    ClearFaults = 0x0D,
    Ping = 0x0E,
    Pong = 0x0F,
}

impl TryFrom<u8> for PacketType {
    type Error = u8;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        match value {
            0x01 => Ok(Self::Hello),
            0x02 => Ok(Self::HelloAck),
            0x03 => Ok(Self::StatusRequest),
            0x04 => Ok(Self::StatusResponse),
            0x05 => Ok(Self::StartRecording),
            0x06 => Ok(Self::StopRecording),
            0x07 => Ok(Self::RecorderEvent),
            0x08 => Ok(Self::ChargerEvent),
            0x09 => Ok(Self::Ack),
            0x0A => Ok(Self::Nack),
            0x0B => Ok(Self::Fault),
            0x0C => Ok(Self::DataChunk),
            0x0D => Ok(Self::ClearFaults),
            0x0E => Ok(Self::Ping),
            0x0F => Ok(Self::Pong),
            other => Err(other),
        }
    }
}

impl From<PacketType> for u8 {
    fn from(value: PacketType) -> Self {
        value as u8
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet {
    pub packet_type: PacketType,
    pub sequence_id: u16,
    pub payload: Vec<u8>,
    pub protocol_version: u8,
}

impl Packet {
    pub fn new(packet_type: PacketType, sequence_id: u16, payload: Vec<u8>) -> Result<Self, &'static str> {
        if payload.len() > MAX_PAYLOAD_BYTES {
            return Err("payload exceeds maximum");
        }
        Ok(Self {
            packet_type,
            sequence_id,
            payload,
            protocol_version: 1,
        })
    }

    pub fn with_version(
        packet_type: PacketType,
        sequence_id: u16,
        payload: Vec<u8>,
        protocol_version: u8,
    ) -> Result<Self, &'static str> {
        if payload.len() > MAX_PAYLOAD_BYTES {
            return Err("payload exceeds maximum");
        }
        Ok(Self {
            packet_type,
            sequence_id,
            payload,
            protocol_version,
        })
    }
}
