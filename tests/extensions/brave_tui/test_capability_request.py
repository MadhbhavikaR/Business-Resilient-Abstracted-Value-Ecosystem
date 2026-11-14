"""Tests for capability request model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_workflows.brave_tui_capability_request import CapabilityRequest


class TestCapabilityRequest:
    """Verify capability request data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        request = CapabilityRequest(
            capability="search.execute",
            workflow_id="wf-001",
            step_id="step-003",
            execution_id="exec-100",
            input={"query": "status"},
        )

        assert request.capability == "search.execute"
        assert request.workflow_id == "wf-001"
        assert request.step_id == "step-003"
        assert request.execution_id == "exec-100"
        assert request.input == {"query": "status"}

    def test_uses_empty_default_input_mapping(self) -> None:
        request = CapabilityRequest(
            capability="search.execute",
            workflow_id="wf-001",
            step_id="step-003",
            execution_id="exec-100",
        )

        assert request.input == {}

    def test_rejects_attribute_mutation(self) -> None:
        request = CapabilityRequest(
            capability="search.execute",
            workflow_id="wf-001",
            step_id="step-003",
            execution_id="exec-100",
        )

        with pytest.raises(FrozenInstanceError):
            request.capability = "other.capability"  # type: ignore[misc]
