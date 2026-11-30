"""Validation of the shared ``agents`` settings section."""

import pytest
from brave_agents_sdk.harness_agents_settings import HarnessAgentsSettings


def test_defaults_apply_when_the_section_is_empty() -> None:
    settings = HarnessAgentsSettings.from_section({})

    assert settings.handoff_retention_days == 30
    assert settings.stop_wait_seconds == 10.0
    assert settings.popup_wait_seconds == 120.0


@pytest.mark.parametrize("bad_value", [0, -1, True, "120"])
def test_popup_wait_seconds_rejects_values_that_are_not_positive_numbers(bad_value: object) -> None:
    with pytest.raises(ValueError, match="agents.popup_wait_seconds must be a number"):
        HarnessAgentsSettings.from_section({"popup_wait_seconds": bad_value})


def test_handoff_retention_days_rejects_zero() -> None:
    with pytest.raises(ValueError, match="agents.handoff_retention_days"):
        HarnessAgentsSettings.from_section({"handoff_retention_days": 0})
