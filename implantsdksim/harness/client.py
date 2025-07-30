from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from implantsdksim.domain.commands import CommandName, DeviceCommand
from implantsdksim.harness.backoff import RetryPolicy
from implantsdksim.protocol.codec import decode_packet, encode_packet
from implantsdksim.protocol.errors import DecodeErrorCode, ProtocolError
from implantsdksim.protocol.packet import Packet, PacketType
from implantsdksim.protocol.payloads import from_json_bytes, to_json_bytes
from implantsdksim.protocol.sequence import SequenceGenerator
from implantsdksim.transport.base import Transport

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ClientResponse:
    packet: Packet | None
    attempts: int
    errors: tuple[str, ...] = ()
    elapsed_s: float = 0.0

    @property
    def ok(self) -> bool:
        return self.packet is not None and self.packet.packet_type is not PacketType.NACK

    def payload_json(self) -> dict:
        if self.packet is None:
            return {}
        return from_json_bytes(self.packet.payload)


class ImplantSdkClient:
    """Host-side SDK facade used to validate retries and parser behavior."""

    def __init__(
        self,
        transport: Transport,
        sequence: SequenceGenerator | None = None,
        max_attempts: int = 3,
        retry_delay_s: float = 0.0,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self.transport = transport
        self.sequence = sequence or SequenceGenerator()
        self.retry_policy = retry_policy or RetryPolicy(max_attempts=max_attempts, initial_delay_s=retry_delay_s)

    def execute(self, command: DeviceCommand) -> ClientResponse:
        if command.name is CommandName.SEND:
            return self.send(command.packet_type(), command.payload.get("payload", {}))
        return self.send(command.packet_type(), command.payload)

    def send(self, packet_type: PacketType, payload: dict | None = None, sequence_id: int | None = None) -> ClientResponse:
        seq = sequence_id if sequence_id is not None else self.sequence.next()
        request = Packet(packet_type, seq, to_json_bytes(payload or {}))
        errors: list[str] = []
        started_at = time.monotonic()

        for attempt in range(1, self.retry_policy.max_attempts + 1):
            raw_responses = self.transport.exchange(encode_packet(request))
            if not raw_responses:
                errors.append("timeout")
                logger.info("attempt %s timed out for seq=%s type=%s", attempt, seq, packet_type.name)
                self._sleep_before_retry(attempt)
                continue

            for raw in raw_responses:
                try:
                    response = decode_packet(raw)
                except ProtocolError as exc:
                    errors.append(exc.code.value)
                    logger.info("attempt %s decoded malformed response: %s", attempt, exc)
                    continue
                if response.sequence_id != seq and response.packet_type is not PacketType.NACK:
                    errors.append(DecodeErrorCode.BAD_PAYLOAD.value)
                    logger.info("attempt %s received mismatched sequence id %s for %s", attempt, response.sequence_id, seq)
                    continue
                return ClientResponse(response, attempt, tuple(errors), time.monotonic() - started_at)

            self._sleep_before_retry(attempt)

        return ClientResponse(None, self.retry_policy.max_attempts, tuple(errors), time.monotonic() - started_at)

    def hello(self) -> ClientResponse:
        return self.send(PacketType.HELLO)

    def status(self) -> ClientResponse:
        return self.send(PacketType.STATUS_REQUEST)

    def start_recording(self) -> ClientResponse:
        return self.send(PacketType.START_RECORDING)

    def stop_recording(self) -> ClientResponse:
        return self.send(PacketType.STOP_RECORDING)

    def charger_event(self, charger_state: str, battery_level: int) -> ClientResponse:
        return self.send(PacketType.CHARGER_EVENT, {"charger_state": charger_state, "battery_level": battery_level})

    def fault(self, code: str, message: str = "") -> ClientResponse:
        return self.send(PacketType.FAULT, {"code": code, "message": message})

    def clear_faults(self) -> ClientResponse:
        return self.send(PacketType.CLEAR_FAULTS)

    def ping(self) -> ClientResponse:
        return self.send(PacketType.PING)

    def _sleep_before_retry(self, attempt: int) -> None:
        delay = self.retry_policy.delay_for_attempt(attempt)
        if delay > 0:
            time.sleep(delay)
