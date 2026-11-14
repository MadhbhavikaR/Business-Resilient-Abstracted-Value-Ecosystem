"""Tests for workflow model contracts in workflows package."""

from brave_tui.tui_workflows.brave_tui_capability_request import CapabilityRequest
from brave_tui.tui_workflows.brave_tui_capability_result import CapabilityResult
from brave_tui_sdk.step_def import StepDef
from brave_tui.tui_workflows.brave_tui_workflow import CANONICAL_STATES, STATE_IDLE, Workflow
from brave_tui_sdk.workflow_definition import WorkflowDefinition


def test_models_capture_workflow_shape_and_canonical_state_set():
    step = StepDef(id="auth", capability="auth.login", owner_extension="auth")
    definition = WorkflowDefinition(
        id="product.create",
        command="/product create",
        steps=(step,),
    )
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type=definition.id,
        command=definition.command,
        status=STATE_IDLE,
    )
    assert definition.steps[0].id == "auth"
    assert workflow.status in CANONICAL_STATES


def test_capability_request_result_models_keep_correlation():
    request = CapabilityRequest(
        capability="cloud.provision",
        workflow_id="wf-1",
        step_id="provision",
        execution_id="exec-1",
        input={"a": 1},
    )
    result = CapabilityResult(
        execution_id="exec-1",
        status="completed",
        output={"ok": True},
    )
    assert request.execution_id == result.execution_id
    assert result.output == {"ok": True}
