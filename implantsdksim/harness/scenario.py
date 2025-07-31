from __future__ import annotations

import json
from pathlib import Path

from implantsdksim.domain.models import Scenario, ScenarioStep
from implantsdksim.harness.validation import validate_step


def load_scenario(path: Path) -> Scenario:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("scenario root must be a JSON object")
    steps = []
    for index, item in enumerate(raw.get("steps", []), start=1):
        if not isinstance(item, dict):
            raise ValueError(f"scenario step {index} must be a JSON object")
        payload = item.get("payload", {})
        if not isinstance(payload, dict):
            raise ValueError(f"scenario step {index} payload must be a JSON object")
        validate_step(item["action"], payload, item.get("fault"), item.get("expect"))
        steps.append(
            ScenarioStep(
            action=item["action"],
            packet_type=item.get("packet_type"),
            payload=payload,
            fault=item.get("fault"),
            expect=item.get("expect"),
            timeout_ms=item.get("timeout_ms"),
        )
        )
    return Scenario(name=raw.get("name", path.stem), seed=int(raw.get("seed", 1)), steps=steps, config=raw.get("config", {}))
