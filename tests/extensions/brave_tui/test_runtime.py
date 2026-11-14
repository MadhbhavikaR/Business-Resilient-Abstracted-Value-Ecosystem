"""Tests for workflow runtime helper contracts."""

import asyncio

import pytest

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_workflows.brave_tui_capability_result import CapabilityResult
from brave_tui.tui_workflows.brave_tui_runtime import WorkflowRuntime
from brave_tui.tui_workflows.brave_tui_workflow import Workflow


class TestWorkflowRuntime:
    """Verify workflow runtime helper methods."""

    def test_transition_rejects_invalid_state(self) -> None:
        runtime = WorkflowRuntime(EventBus())
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )

        with pytest.raises(ValueError, match="invalid workflow state: INVALID"):
            asyncio.run(runtime._transition(workflow, "INVALID"))

    def test_invoke_rejects_non_capability_result(self) -> None:
        runtime = WorkflowRuntime(EventBus())
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )
        request = type("Request", (), {"step_id": "step-1", "execution_id": "exec-1"})()

        with pytest.raises(TypeError, match="capability invoker must return CapabilityResult"):
            asyncio.run(
                runtime._invoke_or_request_reply(
                    request=request,
                    workflow=workflow,
                    capability_invoker=lambda _req: {"status": "completed"},
                )
            )

    def test_invoke_accepts_coroutine_capability_result(self) -> None:
        runtime = WorkflowRuntime(EventBus())
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )
        request = type("Request", (), {"step_id": "step-1", "execution_id": "exec-1"})()

        async def invoker(_req):
            return CapabilityResult(execution_id="exec-1", status="completed", output={"ok": True})

        result = asyncio.run(
            runtime._invoke_or_request_reply(
                request=request,
                workflow=workflow,
                capability_invoker=invoker,
            )
        )

        assert result.execution_id == "exec-1"
        assert result.status == "completed"
        assert result.output == {"ok": True}

    def test_init_rejects_non_positive_request_reply_timeout(self) -> None:
        with pytest.raises(
            ValueError,
            match="request_reply_timeout_seconds must be greater than zero",
        ):
            WorkflowRuntime(EventBus(), request_reply_timeout_seconds=0)

    def test_invoke_uses_configured_request_reply_timeout(self) -> None:
        class StubBus:
            def __init__(self) -> None:
                self.timeout: float | None = None

            async def request_reply(self, request, timeout_seconds: float = 30.0):
                self.timeout = timeout_seconds
                return type(
                    "Reply",
                    (),
                    {
                        "execution_id": request.execution_id,
                        "payload": {"status": "completed", "output": {"ok": True}, "error": {}},
                    },
                )()

        bus = StubBus()
        runtime = WorkflowRuntime(bus, request_reply_timeout_seconds=9.5)
        workflow = Workflow(
            workflow_id="wf-1",
            workflow_type="resource.create",
            command="/resource create",
        )
        request = type(
            "Request",
            (),
            {
                "step_id": "step-1",
                "execution_id": "exec-1",
                "capability": "cap.x",
                "input": {},
            },
        )()

        result = asyncio.run(
            runtime._invoke_or_request_reply(
                request=request,
                workflow=workflow,
                capability_invoker=None,
            )
        )

        assert bus.timeout == 9.5
        assert result.status == "completed"
