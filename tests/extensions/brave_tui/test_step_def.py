"""Tests for workflow step definition model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui_sdk.step_def import StepDef


class TestStepDef:
    """Verify step definition data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        step = StepDef(
            id="step-001",
            capability="search.execute",
            owner_extension="ext.search",
        )

        assert step.id == "step-001"
        assert step.capability == "search.execute"
        assert step.owner_extension == "ext.search"

    def test_rejects_attribute_mutation(self) -> None:
        step = StepDef(
            id="step-001",
            capability="search.execute",
            owner_extension="ext.search",
        )

        with pytest.raises(FrozenInstanceError):
            step.capability = "other.capability"  # type: ignore[misc]
