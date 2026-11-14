"""Tests for workflow runtime state model module."""

from brave_tui.tui_workflows.brave_tui_workflow import (
    CANONICAL_STATES,
    STATE_CANCELLED,
    STATE_COMPLETED,
    STATE_EXPIRED,
    STATE_FAILED,
    STATE_IDLE,
    STATE_INPUT,
    STATE_INTERRUPTED,
    STATE_PERSISTED,
    STATE_RETRYING,
    STATE_RUNNING,
    STATE_SKIPPED,
    STATE_WAITING,
    Workflow,
)


class TestWorkflow:
    """Verify workflow state model behavior."""

    def test_canonical_states_include_all_declared_constants(self) -> None:
        assert CANONICAL_STATES == {
            STATE_IDLE,
            STATE_INPUT,
            STATE_WAITING,
            STATE_RUNNING,
            STATE_RETRYING,
            STATE_COMPLETED,
            STATE_FAILED,
            STATE_CANCELLED,
            STATE_SKIPPED,
            STATE_INTERRUPTED,
            STATE_PERSISTED,
            STATE_EXPIRED,
        }

    def test_preserves_explicit_values_and_default_status(self) -> None:
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )

        assert workflow.workflow_id == "wf-1"
        assert workflow.workflow_type == "resource.create"
        assert workflow.command == "/resource create"
        assert workflow.status == STATE_IDLE
        assert workflow.current_step is None

    def test_uses_isolated_mutable_defaults_per_instance(self) -> None:
        first = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )
        second = Workflow(
            workflow_id="wf-2",
            workflow_type="resource.update",
            command="/resource update",
        )

        first.context["key"] = "value"
        first.participating_extensions.append("ext.resource")

        assert second.context == {}
        assert second.participating_extensions == []
