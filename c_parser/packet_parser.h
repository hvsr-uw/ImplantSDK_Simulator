#ifndef IMPLANTSDK_PACKET_PARSER_H
#define IMPLANTSDK_PACKET_PARSER_H

#include <stddef.h>
#include <stdint.h>

#define IMPLANTSDK_MAGIC 0xA5
#define IMPLANTSDK_HEADER_SIZE 7
#define IMPLANTSDK_FRAME_OVERHEAD 8
#define IMPLANTSDK_MAX_PAYLOAD_BYTES 4096

typedef enum {
    IMPLANTSDK_PARSE_OK = 0,
    IMPLANTSDK_PARSE_EMPTY,
    IMPLANTSDK_PARSE_TRUNCATED,
    IMPLANTSDK_PARSE_BAD_MAGIC,
    IMPLANTSDK_PARSE_LENGTH_MISMATCH,
    IMPLANTSDK_PARSE_BAD_CHECKSUM,
    IMPLANTSDK_PARSE_PAYLOAD_TOO_LARGE
} implantsdk_parse_status;

typedef struct {
    uint8_t protocol_version;
    uint8_t packet_type;
    uint16_t payload_len;
    uint16_t sequence_id;
    const uint8_t *payload;
} implantsdk_packet_view;

implantsdk_parse_status implantsdk_parse_packet(
    const uint8_t *raw,
    size_t raw_len,
    implantsdk_packet_view *out
);

#endif
