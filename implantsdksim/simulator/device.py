from __future__ import annotations

import logging
from uuid import uuid4

from implantsdksim.domain.models import DeviceState, Direction, TraceRecord
from implantsdksim.health import HealthReport, build_health_report
from implantsdksim.protocol.codec import decode_packet, encode_packet
from implantsdksim.protocol.errors import ProtocolError
from implantsdksim.protocol.packet import Packet, PacketType
from implantsdksim.protocol.payloads import (
    ChargerEventPayload,
    ChargerState,
    ConnectionState,
    ErrorPayload,
    RecorderEventPayload,
    RecorderState,
    StatusPayload,
    from_json_bytes,
    to_json_bytes,
)
from implantsdksim.repository.trace_store import TraceStore
from implantsdksim.simulator.faults import FaultInjector, FaultKind

logger = logging.getLogger(__name__)


class ImplantSimulator:
    """Stateful local simulator for the implant packet protocol.

    The simulator intentionally keeps transport concerns outside this class. It
    receives raw frames, applies protocol/state-machine rules, and returns raw
    frames so the same core can back in-memory, socket, or replay transports.
    """

    def __init__(
        self,
        state: DeviceState | None = None,
        trace_store: TraceStore | None = None,
        fault_injector: FaultInjector | None = None,
    ) -> None:
        self.state = state or DeviceState()
        self.trace_store = trace_store
        self.fault_injector = fault_injector or FaultInjector()
        self._response_cache: dict[int, Packet] = {}

    def handle_bytes(self, raw: bytes, fault: FaultKind | None = None) -> list[bytes]:
        if self.state.connection_state is ConnectionState.OFFLINE:
            logger.warning("device offline; dropping host packet")
            self.state.dropped_responses += 1
            self._trace(TraceRecord.malformed(Direction.HOST_TO_DEVICE, raw, "offline_drop", "device is offline"))
            return []

        try:
            request = decode_packet(raw)
        except ProtocolError as exc:
            logger.warning("malformed host packet: %s", exc)
            self._trace(TraceRecord.malformed(Direction.HOST_TO_DEVICE, raw, "decode_error", str(exc)))
            response = Packet(PacketType.NACK, 0, to_json_bytes(ErrorPayload(exc.code.value, exc.message)))
            return [encode_packet(response)]

        self._trace(TraceRecord.from_packet(Direction.HOST_TO_DEVICE, raw, request, "received"))
        self.state.mark_handled()
        response = self._handle_packet(request)
        self._response_cache[request.sequence_id] = response
        self._trim_response_cache()
        decision = self.fault_injector.apply(response, fault)
        for response_raw in decision.responses:
            self._trace_response(response_raw, decision.detail)
        return decision.responses

    def _handle_packet(self, request: Packet) -> Packet:
        duplicate = request.sequence_id in self._response_cache
        self.state.last_sequence_id = request.sequence_id
        if duplicate:
            return self._response_cache[request.sequence_id]

        try:
            if request.packet_type is PacketType.HELLO:
                if self.state.connection_state is not ConnectionState.FAULTED:
                    self.state.connection_state = ConnectionState.CONNECTED
                return Packet(PacketType.HELLO_ACK, request.sequence_id, to_json_bytes({"firmware_version": self.state.firmware_version}))

            if request.packet_type is PacketType.PING:
                return Packet(PacketType.PONG, request.sequence_id, to_json_bytes(self.health().as_dict()))

            if request.packet_type is PacketType.STATUS_REQUEST:
                return Packet(PacketType.STATUS_RESPONSE, request.sequence_id, to_json_bytes(self._status_payload()))

            if request.packet_type is PacketType.START_RECORDING:
                allowed, reason = self.state.is_recording_allowed()
                if not allowed:
                    return self._nack(request, "recording_blocked", reason)
                self.state.recorder_state = RecorderState.RECORDING
                event = RecorderEventPayload(str(uuid4()), 0, {"transition": "started"})
                return Packet(PacketType.RECORDER_EVENT, request.sequence_id, to_json_bytes(event))

            if request.packet_type is PacketType.STOP_RECORDING:
                self.state.recorder_state = RecorderState.IDLE
                event = RecorderEventPayload(str(uuid4()), 128, {"transition": "stopped"})
                return Packet(PacketType.RECORDER_EVENT, request.sequence_id, to_json_bytes(event))

            if request.packet_type is PacketType.CHARGER_EVENT:
                payload = from_json_bytes(request.payload)
                self.state.charger_state = ChargerState(payload["charger_state"])
                self.state.battery_level = self._normalize_battery(payload.get("battery_level", self.state.battery_level))
                if self.state.charger_state in {ChargerState.CHARGING, ChargerState.CONNECTED}:
                    self.state.recorder_state = RecorderState.IDLE
                if self.state.connection_state is ConnectionState.CONNECTED and self.state.battery_level < 20:
                    self.state.connection_state = ConnectionState.DEGRADED
                return Packet(PacketType.ACK, request.sequence_id, to_json_bytes({"accepted": True}))

            if request.packet_type is PacketType.FAULT:
                payload = from_json_bytes(request.payload)
                fault_code = str(payload.get("code", "simulated_fault"))
                self.state.connection_state = ConnectionState.FAULTED
                self.state.recorder_state = RecorderState.FAULTED
                if fault_code not in self.state.active_faults:
                    self.state.active_faults.append(fault_code)
                return Packet(PacketType.ACK, request.sequence_id, to_json_bytes({"faulted": fault_code}))

            if request.packet_type is PacketType.CLEAR_FAULTS:
                self.state.active_faults.clear()
                self.state.connection_state = ConnectionState.CONNECTED
                self.state.recorder_state = RecorderState.IDLE
                return Packet(PacketType.ACK, request.sequence_id, to_json_bytes({"cleared": True}))

            return self._nack(request, "unsupported_command", f"{request.packet_type.name} is not a host command")
        except (KeyError, ValueError, TypeError) as exc:
            return self._nack(request, "bad_payload", str(exc))

    def _status_payload(self) -> StatusPayload:
        return StatusPayload(
            connection_state=self.state.connection_state,
            battery_level=self.state.battery_level,
            charger_state=self.state.charger_state,
            recorder_state=self.state.recorder_state,
            firmware_version=self.state.firmware_version,
            active_faults=tuple(self.state.active_faults),
        )

    def _uptime(self) -> float:
        from time import time

        return time() - self.state.boot_time

    def _normalize_battery(self, value: object) -> int:
        battery = int(value)
        if not 0 <= battery <= 100:
            raise ValueError("battery_level must be 0..100")
        return battery

    def _nack(self, request: Packet, code: str, message: str) -> Packet:
        return Packet(PacketType.NACK, request.sequence_id, to_json_bytes(ErrorPayload(code, message)))

    def _trace(self, record: TraceRecord) -> None:
        if self.trace_store is not None:
            self.trace_store.append(record)

    def _trace_response(self, raw: bytes, detail: str = "") -> None:
        try:
            packet = decode_packet(raw)
            self._trace(TraceRecord.from_packet(Direction.DEVICE_TO_HOST, raw, packet, "sent", detail))
        except ProtocolError as exc:
            self._trace(TraceRecord.malformed(Direction.DEVICE_TO_HOST, raw, "injected_malformed", detail or str(exc)))

    def _trim_response_cache(self) -> None:
        if len(self._response_cache) <= self.state.response_cache_size:
            return
        oldest = sorted(self._response_cache)[: len(self._response_cache) - self.state.response_cache_size]
        for sequence_id in oldest:
            del self._response_cache[sequence_id]

    def health(self) -> HealthReport:
        return build_health_report(self.state, cache_entries=len(self._response_cache))
