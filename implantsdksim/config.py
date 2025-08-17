from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RetryPolicyConfig:
    max_attempts: int = 3
    initial_delay_s: float = 0.0
    backoff_multiplier: float = 1.0
    max_delay_s: float = 1.0

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("retry.max_attempts must be >= 1")
        if self.initial_delay_s < 0:
            raise ValueError("retry.initial_delay_s must be >= 0")
        if self.backoff_multiplier < 1:
            raise ValueError("retry.backoff_multiplier must be >= 1")
        if self.max_delay_s < self.initial_delay_s:
            raise ValueError("retry.max_delay_s must be >= retry.initial_delay_s")


@dataclass(frozen=True)
class SimulatorConfig:
    seed: int = 1
    firmware_version: str = "sim-fw-2.4.1"
    initial_battery_level: int = 86
    response_cache_size: int = 64

    def __post_init__(self) -> None:
        if not 0 <= self.initial_battery_level <= 100:
            raise ValueError("simulator.initial_battery_level must be 0..100")
        if self.response_cache_size < 1:
            raise ValueError("simulator.response_cache_size must be >= 1")
        if not self.firmware_version:
            raise ValueError("simulator.firmware_version must not be empty")


@dataclass(frozen=True)
class HarnessConfig:
    retry: RetryPolicyConfig = field(default_factory=RetryPolicyConfig)
    simulator: SimulatorConfig = field(default_factory=SimulatorConfig)
    trace_jsonl: Path | None = None


def load_config(path: Path | None = None, environ: dict[str, str] | None = None) -> HarnessConfig:
    env = environ or os.environ
    raw: dict[str, Any] = {}
    if path is not None:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("configuration root must be a JSON object")

    retry_raw = dict(raw.get("retry", {}))
    simulator_raw = dict(raw.get("simulator", {}))

    if "IMPLANTSIM_MAX_ATTEMPTS" in env:
        retry_raw["max_attempts"] = int(env["IMPLANTSIM_MAX_ATTEMPTS"])
    if "IMPLANTSIM_INITIAL_DELAY_S" in env:
        retry_raw["initial_delay_s"] = float(env["IMPLANTSIM_INITIAL_DELAY_S"])
    if "IMPLANTSIM_SEED" in env:
        simulator_raw["seed"] = int(env["IMPLANTSIM_SEED"])

    trace_value = raw.get("trace_jsonl")
    return HarnessConfig(
        retry=RetryPolicyConfig(**retry_raw),
        simulator=SimulatorConfig(**simulator_raw),
        trace_jsonl=Path(trace_value) if trace_value else None,
    )
