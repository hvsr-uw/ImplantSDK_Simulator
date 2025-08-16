//! Rust packet codec for the ImplantSDKSim binary protocol.
//!
//! The Python simulator owns orchestration and scenarios. This crate mirrors
//! the byte-level protocol in a systems language so packet parsing can be
//! tested independently from the Python runtime.

pub mod codec;
pub mod error;
pub mod packet;

pub use codec::{checksum, corrupt_checksum, decode_packet, encode_packet};
pub use error::{DecodeError, DecodeErrorCode};
pub use packet::{Packet, PacketType, FRAME_OVERHEAD, HEADER_SIZE, MAGIC, MAX_PAYLOAD_BYTES};
