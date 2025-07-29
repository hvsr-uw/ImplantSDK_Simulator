from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_delay_s: float = 0.0
    backoff_multiplier: float = 1.0
    max_delay_s: float = 1.0

    def delay_for_attempt(self, attempt: int) -> float:
        if attempt < 1 or attempt >= self.max_attempts:
            return 0.0
        delay = self.initial_delay_s * (self.backoff_multiplier ** (attempt - 1))
        return min(delay, self.max_delay_s)

    @classmethod
    def from_config(cls, config) -> "RetryPolicy":
        return cls(
            max_attempts=config.max_attempts,
            initial_delay_s=config.initial_delay_s,
            backoff_multiplier=config.backoff_multiplier,
            max_delay_s=config.max_delay_s,
        )
