"""Workflow runtime with flat ordered state transitions."""

from __future__ import annotations

import asyncio
from uuid import uuid4

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_events.brave_tui_event_envelope import EventEnvelope
from brave_tui.tui_workflows.brave_tui_capability_request import CapabilityRequest
from brave_tui.tui_workflows.brave_tui_capability_result import CapabilityResult
from brave_tui.tui_workflows.brave_tui_workflow import (
    CANONICAL_STATES,
    STATE_CANCELLED,
    STATE_COMPLETED,
    STATE_FAILED,
    STATE_IDLE,
    STATE_INPUT,
    STATE_RUNNING,
    STATE_WAITING,
    Workflow,
)
from brave_tui_sdk.workflow_definition import WorkflowDefinition


def _notify_app(app: object | None, hook: str, *args: object) -> None:
    """Call a lifecycle hook on the app when the app provides it."""
    handler = getattr(app, hook, None)
    if callable(handler):
        handler(*args)


def _cancel_requested(app: object | None) -> bool:
    handler = getattr(app, "workflow_cancel_requested", None)
    return bool(handler()) if callable(handler) else False


class WorkflowRuntime:
    """Executes flat workflow definitions through a capability invoker."""

    def __init__(self, event_bus: EventBus, request_reply_timeout_seconds: float = 30.0) -> None:
        if request_reply_timeout_seconds <= 0:
            raise ValueError("request_reply_timeout_seconds must be greater than zero")
        self._bus = event_bus
        self._request_reply_timeout_seconds = request_reply_timeout_seconds

    async def run_definition(
        self,
        definition: WorkflowDefinition,
        context: dict[str, object] | None,
        capability_invoker,
        app: object | None = None,
    ) -> Workflow:
        """Execute a workflow definition and emit lifecycle events."""
        workflow_id = str(uuid4())
        workflow = Workflow(
            workflow_id=workflow_id,
            workflow_type=definition.id,
            command=definition.command,
            status=STATE_IDLE,
            context=dict(context or {}),
            participating_extensions=[],
        )
        await self._transition(workflow, STATE_RUNNING)
        await self._emit("workflow.started", workflow, payload={"workflow_type": definition.id})
        _notify_app(app, "workflow_started", workflow.workflow_id, definition.id)

        try:
            for step in definition.steps:
                if _cancel_requested(app):
                    await self._transition(workflow, STATE_CANCELLED)
                    await self._emit("workflow.cancelled", workflow)
                    return workflow
                workflow.current_step = step.id
                _notify_app(app, "workflow_step", step.id)
                if step.owner_extension not in workflow.participating_extensions:
                    workflow.participating_extensions.append(step.owner_extension)
                await self._emit("step.entered", workflow, step_id=step.id)

                if step.capability == "input.required":
                    await self._transition(workflow, STATE_INPUT)
                    await self._emit(
                        "step.input_required",
                        workflow,
                        step_id=step.id,
                        payload={"schema": workflow.context.get("input_schema", {})},
                    )
                    await self._transition(workflow, STATE_RUNNING)

                await self._transition(workflow, STATE_WAITING)
                request = CapabilityRequest(
                    capability=step.capability,
                    workflow_id=workflow.workflow_id,
                    step_id=step.id,
                    execution_id=str(uuid4()),
                    input=dict(workflow.context),
                )
                await self._emit(
                    "capability.requested",
                    workflow,
                    step_id=step.id,
                    execution_id=request.execution_id,
                    payload=self._capability_payload(request),
                )

                result = await self._invoke_or_request_reply(
                    request=request,
                    workflow=workflow,
                    capability_invoker=capability_invoker,
                )

                if result.status == "cancelled":
                    await self._transition(workflow, STATE_CANCELLED)
                    await self._emit("workflow.cancelled", workflow)
                    return workflow
                if result.status == "failed":
                    await self._transition(workflow, STATE_FAILED)
                    await self._emit(
                        "step.failed",
                        workflow,
                        step_id=step.id,
                        execution_id=result.execution_id,
                        payload={"error": result.error},
                    )
                    await self._emit(
                        "workflow.failed",
                        workflow,
                        payload={"error": result.error},
                    )
                    return workflow

                workflow.context.update(result.output)
                await self._emit(
                    "step.completed",
                    workflow,
                    step_id=step.id,
                    execution_id=result.execution_id,
                    payload={"output": result.output},
                )
                await self._transition(workflow, STATE_RUNNING)

            await self._transition(workflow, STATE_COMPLETED)
            await self._emit("workflow.completed", workflow)
            return workflow
        finally:
            _notify_app(app, "workflow_finished")

    async def _invoke_or_request_reply(self, request, workflow, capability_invoker):
        if capability_invoker is None:
            reply = await self._bus.request_reply(
                EventEnvelope.create(
                    event_type="capability.requested",
                    source_extension="tui",
                    workflow_id=workflow.workflow_id,
                    step_id=request.step_id,
                    execution_id=request.execution_id,
                    payload=self._capability_payload(request),
                ),
                timeout_seconds=self._request_reply_timeout_seconds,
            )
            return CapabilityResult(
                execution_id=reply.execution_id or request.execution_id,
                status=str(reply.payload.get("status", "failed")),
                output=dict(reply.payload.get("output", {})),
                error=dict(reply.payload.get("error", {})),
            )

        maybe_result = capability_invoker(request)
        if asyncio.iscoroutine(maybe_result):
            maybe_result = await maybe_result
        if not isinstance(maybe_result, CapabilityResult):
            raise TypeError("capability invoker must return CapabilityResult")
        return maybe_result

    def _capability_payload(self, request: CapabilityRequest) -> dict[str, object]:
        return {
            "capability": request.capability,
            "input": request.input,
        }

    async def _transition(self, workflow: Workflow, new_state: str) -> None:
        if new_state not in CANONICAL_STATES:
            raise ValueError(f"invalid workflow state: {new_state}")
        workflow.status = new_state

    async def _emit(
        self,
        event_type: str,
        workflow: Workflow,
        step_id: str | None = None,
        execution_id: str | None = None,
        payload: dict[str, object] | None = None,
    ) -> None:
        await self._bus.publish(
            EventEnvelope.create(
                event_type=event_type,
                source_extension="tui",
                workflow_id=workflow.workflow_id,
                step_id=step_id,
                execution_id=execution_id,
                payload=dict(payload or {}),
            )
        )
