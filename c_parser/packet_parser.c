#include "packet_parser.h"

static uint8_t checksum(const uint8_t *data, size_t len) {
    uint16_t sum = 0;
    for (size_t i = 0; i < len; ++i) {
        sum = (uint16_t)((sum + data[i]) & 0xFF);
    }
    return (uint8_t)sum;
}

implantsdk_parse_status implantsdk_parse_packet(
    const uint8_t *raw,
    size_t raw_len,
    implantsdk_packet_view *out
) {
    if (raw == 0 || raw_len == 0) {
        return IMPLANTSDK_PARSE_EMPTY;
    }
    if (raw_len < IMPLANTSDK_FRAME_OVERHEAD) {
        return IMPLANTSDK_PARSE_TRUNCATED;
    }
    if (raw[0] != IMPLANTSDK_MAGIC) {
        return IMPLANTSDK_PARSE_BAD_MAGIC;
    }

    uint16_t payload_len = (uint16_t)((raw[3] << 8) | raw[4]);
    if (payload_len > IMPLANTSDK_MAX_PAYLOAD_BYTES) {
        return IMPLANTSDK_PARSE_PAYLOAD_TOO_LARGE;
    }
    if (raw_len != (size_t)(IMPLANTSDK_FRAME_OVERHEAD + payload_len)) {
        return IMPLANTSDK_PARSE_LENGTH_MISMATCH;
    }
    if (checksum(raw, raw_len - 1) != raw[raw_len - 1]) {
        return IMPLANTSDK_PARSE_BAD_CHECKSUM;
    }

    if (out != 0) {
        out->protocol_version = raw[1];
        out->packet_type = raw[2];
        out->payload_len = payload_len;
        out->sequence_id = (uint16_t)((raw[5] << 8) | raw[6]);
        out->payload = &raw[7];
    }
    return IMPLANTSDK_PARSE_OK;
}
