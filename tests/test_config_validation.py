import json

import pytest

from implantsdksim.config import RetryPolicyConfig, load_config
from implantsdksim.harness.scenario import load_scenario
from implantsdksim.harness.validation import ScenarioValidationError


def test_config_loads_file_and_environment_overrides(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "retry": {"max_attempts": 2, "initial_delay_s": 0.01},
                "simulator": {"initial_battery_level": 55},
            }
        ),
        encoding="utf-8",
    )

    config = load_config(path, environ={"IMPLANTSIM_MAX_ATTEMPTS": "5", "IMPLANTSIM_SEED": "99"})

    assert config.retry.max_attempts == 5
    assert config.retry.initial_delay_s == 0.01
    assert config.simulator.seed == 99
    assert config.simulator.initial_battery_level == 55


def test_config_rejects_invalid_retry_policy():
    with pytest.raises(ValueError):
        RetryPolicyConfig(max_attempts=0)


def test_scenario_validation_rejects_bad_charger_state(tmp_path):
    scenario = tmp_path / "bad.json"
    scenario.write_text(
        json.dumps(
            {
                "name": "bad",
                "steps": [
                    {
                        "action": "charger_event",
                        "payload": {"charger_state": "hovering", "battery_level": 50},
                        "expect": "ACK",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ScenarioValidationError):
        load_scenario(scenario)
