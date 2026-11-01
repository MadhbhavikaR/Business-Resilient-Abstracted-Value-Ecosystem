"""Tests for workflow runtime transitions and event emissions."""

import asyncio

from tui_events.event_bus import EventBus
from tui_workflows.capability_result import CapabilityResult
from tui_workflows.runtime import WorkflowRuntime
from tui_workflows.step_def import StepDef
from tui_workflows.workflow import STATE_CANCELLED, STATE_COMPLETED, STATE_FAILED
from tui_workflows.workflow_definition import WorkflowDefinition


class FakeApp:
    def __init__(self) -> None:
        self.locked_mode = False

    def set_locked_mode(self, value: bool) -> None:
        self.locked_mode = bool(value)


def test_workflow_completes_and_emits_events():
    bus = EventBus()
    events: list[str] = []
    bus.subscribe("*", lambda event: events.append(event.event_type))
    runtime = WorkflowRuntime(bus)

    definition = WorkflowDefinition(
        id="product.create",
        command="/product create",
        steps=(
            StepDef(id="auth", capability="auth.login", owner_extension="auth"),
            StepDef(id="provision", capability="cloud.provision", owner_extension="cloud"),
        ),
    )

    async def _run() -> None:
        app = FakeApp()

        def invoker(request):
            return CapabilityResult(
                execution_id=request.execution_id,
                status="completed",
                output={f"{request.step_id}.done": True},
            )

        workflow = await runtime.run_definition(
            definition,
            context={},
            capability_invoker=invoker,
            app=app,
        )
        assert workflow.status == STATE_COMPLETED
        assert app.locked_mode is False

    asyncio.run(_run())
    assert "workflow.started" in events
    assert "step.entered" in events
    assert "step.completed" in events
    assert "workflow.completed" in events


def test_workflow_handles_input_required_and_failure():
    bus = EventBus()
    runtime = WorkflowRuntime(bus)
    definition = WorkflowDefinition(
        id="wf",
        command="/wf",
        steps=(
            StepDef(id="prompt", capability="input.required", owner_extension="ui"),
            StepDef(id="do", capability="task.run", owner_extension="task"),
        ),
    )

    async def _run() -> None:
        def invoker(request):
            if request.step_id == "do":
                return CapabilityResult(
                    execution_id=request.execution_id,
                    status="failed",
                    error={"message": "boom"},
                )
            return CapabilityResult(execution_id=request.execution_id, status="completed")

        workflow = await runtime.run_definition(definition, context={}, capability_invoker=invoker)
        assert workflow.status == STATE_FAILED

    asyncio.run(_run())


def test_workflow_handles_cancelled_result():
    bus = EventBus()
    runtime = WorkflowRuntime(bus)
    definition = WorkflowDefinition(
        id="wf",
        command="/wf",
        steps=(StepDef(id="a", capability="x", owner_extension="ext"),),
    )

    async def _run() -> None:
        def invoker(request):
            return CapabilityResult(execution_id=request.execution_id, status="cancelled")

        workflow = await runtime.run_definition(definition, context={}, capability_invoker=invoker)
        assert workflow.status == STATE_CANCELLED

    asyncio.run(_run())
