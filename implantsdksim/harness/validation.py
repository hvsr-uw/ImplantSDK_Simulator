from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from implantsdksim.domain.commands import CommandName, DeviceCommand
from implantsdksim.protocol.packet import PacketType
from implantsdksim.protocol.payloads import ChargerState
from implantsdksim.simulator.faults import FaultKind


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    message: str


class ScenarioValidationError(ValueError):
    def __init__(self, issues: list[ValidationIssue]) -> None:
        self.issues = issues
        detail = "; ".join(f"{issue.field}: {issue.message}" for issue in issues)
        super().__init__(detail)


def validate_step(action: str, payload: dict[str, Any], fault: str | None, expect: str | None) -> DeviceCommand:
    issues: list[ValidationIssue] = []
    try:
        command = DeviceCommand.from_scenario(action, payload)
    except ValueError:
        issues.append(ValidationIssue("action", f"unsupported action '{action}'"))
        command = DeviceCommand(CommandName.STATUS)

    if fault is not None:
        try:
            FaultKind(fault)
        except ValueError:
            issues.append(ValidationIssue("fault", f"unsupported fault '{fault}'"))

    if expect is not None and expect not in PacketType.__members__ and expect != "NO_RESPONSE":
        issues.append(ValidationIssue("expect", f"unsupported expected packet '{expect}'"))

    if command.name is CommandName.CHARGER_EVENT:
        if "charger_state" not in payload:
            issues.append(ValidationIssue("payload.charger_state", "required"))
        else:
            try:
                ChargerState(str(payload["charger_state"]))
            except ValueError:
                issues.append(ValidationIssue("payload.charger_state", "unsupported charger state"))
        _validate_battery(payload, issues)

    if command.name is CommandName.SEND:
        packet_type = payload.get("packet_type")
        if packet_type not in PacketType.__members__:
            issues.append(ValidationIssue("payload.packet_type", "must be a PacketType enum name"))

    if issues:
        raise ScenarioValidationError(issues)
    return command


def _validate_battery(payload: dict[str, Any], issues: list[ValidationIssue]) -> None:
    if "battery_level" not in payload:
        issues.append(ValidationIssue("payload.battery_level", "required"))
        return
    try:
        battery = int(payload["battery_level"])
    except (TypeError, ValueError):
        issues.append(ValidationIssue("payload.battery_level", "must be an integer"))
        return
    if not 0 <= battery <= 100:
        issues.append(ValidationIssue("payload.battery_level", "must be 0..100"))
