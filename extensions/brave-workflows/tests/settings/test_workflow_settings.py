"""Settings validation: defaults, types, and range checks."""

from pathlib import Path

import pytest
from brave_workflows.settings.brave_workflows_workflow_settings import WorkflowSettings


def test_defaults_resolve_paths_against_extension_root(tmp_path: Path) -> None:
    settings = WorkflowSettings.from_config({}, tmp_path)

    assert settings.workflows_dir == tmp_path / "workflows"
    assert settings.default_harness == "copilot"
    assert settings.harness_timeout_seconds == 300
    assert settings.harness_max_attempts == 3
    assert settings.max_transitions == 100
    assert settings.max_ai_attempts == 10


def test_explicit_values_override_defaults(tmp_path: Path) -> None:
    config = {
        "default_harness": "pi",
        "harness_timeout_seconds": 12.5,
        "harness_max_attempts": 1,
        "max_transitions": 5,
        "max_ai_attempts": 2,
    }

    settings = WorkflowSettings.from_config(config, tmp_path)

    assert settings.default_harness == "pi"
    assert settings.harness_timeout_seconds == 12.5
    assert settings.max_transitions == 5


def test_stale_limit_defaults_to_thirty_minutes(tmp_path: Path) -> None:
    settings = WorkflowSettings.from_config({}, tmp_path)

    assert settings.stale_run_seconds == 1800


@pytest.mark.parametrize(
    "config",
    [
        {"harness_timeout_seconds": 100, "harness_max_attempts": 3, "stale_run_seconds": 300},
        {"harness_timeout_seconds": 100, "harness_max_attempts": 3, "stale_run_seconds": 200},
    ],
)
def test_stale_limit_must_exceed_longest_harness_step(tmp_path: Path, config: dict) -> None:
    with pytest.raises(ValueError, match="stale_run_seconds must be greater"):
        WorkflowSettings.from_config(config, tmp_path)


def test_stale_limit_above_longest_harness_step_is_accepted(tmp_path: Path) -> None:
    config = {"harness_timeout_seconds": 100, "harness_max_attempts": 3, "stale_run_seconds": 301}

    assert WorkflowSettings.from_config(config, tmp_path).stale_run_seconds == 301


@pytest.mark.parametrize(
    "config",
    [
        {"harness_max_attempts": 0},
        {"max_transitions": 0},
        {"harness_timeout_seconds": -1},
        {"max_ai_attempts": "many"},
        {"default_harness": ""},
    ],
)
def test_invalid_values_are_rejected(tmp_path: Path, config: dict) -> None:
    with pytest.raises(ValueError):
        WorkflowSettings.from_config(config, tmp_path)
