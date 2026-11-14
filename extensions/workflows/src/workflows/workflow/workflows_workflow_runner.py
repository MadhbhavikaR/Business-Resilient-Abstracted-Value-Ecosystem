"""Executes one Serverless workflow as a deterministic state machine.

The runner owns control flow only. It walks states in order, delegates each
action to a step handler, records a checkpoint, and emits the run events.
The runner never calls an AI model itself.
"""

from __future__ import annotations

import logging
from typing import Any

from workflows.git.workflows_git_error import GitError
from workflows.kernel.workflows_budget_exceeded_error import BudgetExceededError
from workflows.kernel.workflows_context_store import ContextStore
from workflows.kernel.workflows_run_event_emitter import RunEventEmitter
from workflows.kernel.workflows_run_event_factory import RunEventFactory
from workflows.kernel.workflows_run_event_publisher import RunEventPublisher
from workflows.kernel.workflows_run_event_type import RunEventType
from workflows.kernel.workflows_run_state_machine import RunStateMachine
from workflows.kernel.workflows_run_status import RunStatus
from workflows.workflow.workflows_operation_parser import OperationParser
from workflows.workflow.workflows_run_cursor import RunCursor
from workflows.workflow.workflows_run_position import RunPosition
from workflows.workflow.workflows_step_call_builder import StepCallBuilder
from workflows.workflow.workflows_step_environment import StepEnvironment
from workflows.workflow.workflows_step_handler_registry import StepHandlerRegistry
from workflows.workflow.workflows_template_renderer import TemplateRenderer
from workflows.workflow.workflows_workflow_cancelled_error import WorkflowCancelledError
from workflows.workflow.workflows_workflow_error import WorkflowError
from workflows.workflow.workflows_workflow_graph import WorkflowGraph
from workflows.workflow.workflows_workflow_run_request import WorkflowRunRequest
from workflows.workflow.workflows_workflow_run_result import WorkflowRunResult
from workflows.workflow.workflows_workflow_timeout_error import WorkflowTimeoutError

_RUNNER_SOURCE = "workflow.runner"
_LOG = logging.getLogger(__name__)


class WorkflowRunner:
    """Runs a workflow request to a terminal result.

    Args:
        handlers: Strategies, one per operation kind.
        renderer: Resolves expressions in action arguments.
        parser: Parses operation URIs.
    """

    def __init__(
        self, handlers: StepHandlerRegistry, renderer: TemplateRenderer, parser: OperationParser
    ) -> None:
        self._handlers = handlers
        self._renderer = renderer
        self._parser = parser

    def run(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        """Execute the run, or continue it from its resume point, to a terminal result.

        Failures, timeouts, budget overruns, and cancellation become a result status.
        They do not escape this method.
        """
        graph = WorkflowGraph(request.definition)
        machine = RunStateMachine()
        context = ContextStore(request.inputs)
        resume = request.resume_point
        start = RunPosition(graph.start_state, 0) if resume is None else resume.position
        if resume is not None:
            for step_name, output in resume.steps.items():
                context.record_step(step_name, output)
        cursor = RunCursor(start)
        emitter = self._build_emitter(request)
        env = StepEnvironment(emitter=emitter, budget=request.budget, cancel_token=request.cancel_token)
        builder = StepCallBuilder(graph, self._renderer, self._parser)
        workflow_id = request.definition.workflow_id
        machine.transition_to(RunStatus.RUNNING)
        payload: dict[str, Any] = {"workflowId": workflow_id}
        event_type = RunEventType.WORKFLOW_STARTED
        if resume is not None:
            event_type = RunEventType.WORKFLOW_RESUMED
            payload.update(start.to_dict())
        emitter.emit(event_type.value, _RUNNER_SOURCE, payload=payload)
        self._checkpoint(request, RunStatus.RUNNING, context, cursor.position)
        git = request.git_transaction
        if git is not None and not git.enabled:
            emitter.emit(RunEventType.GIT_DISABLED.value, _RUNNER_SOURCE, payload={"message": git.warning})
        try:
            if git is not None and git.enabled:
                git.begin()
            self._walk(graph, builder, env, request, context, emitter, cursor)
        except WorkflowCancelledError as error:
            return self._finish(request, machine, context, emitter, cursor, RunStatus.CANCELLED, str(error))
        except WorkflowTimeoutError as error:
            return self._finish(request, machine, context, emitter, cursor, RunStatus.TIMED_OUT, str(error))
        except (WorkflowError, BudgetExceededError) as error:
            return self._finish(request, machine, context, emitter, cursor, RunStatus.FAILED, str(error))
        return self._finish(request, machine, context, emitter, cursor, RunStatus.SUCCEEDED, "")

    def _walk(
        self,
        graph: WorkflowGraph,
        builder: StepCallBuilder,
        env: StepEnvironment,
        request: WorkflowRunRequest,
        context: ContextStore,
        emitter: RunEventEmitter,
        cursor: RunCursor,
    ) -> None:
        state_name = cursor.position.state_name
        first_index = cursor.position.action_index
        while state_name is not None:
            self._check_cancelled(request)
            state = graph.state(state_name)
            actions = list(getattr(state, "actions", []) or [])
            if first_index > len(actions):
                raise WorkflowError(
                    f"resume position {first_index} is past the last action of state '{state_name}'"
                )
            if first_index == 0:
                env.budget.spend_transition()
            for index in range(first_index, len(actions)):
                call = builder.build(state, actions[index], context.snapshot())
                emitter.emit(
                    RunEventType.STEP_STARTED.value,
                    _RUNNER_SOURCE,
                    call.step_name,
                    {"stateName": call.state_name, "operation": call.operation.kind.value},
                )
                handler = self._handlers.get(call.operation.kind)
                output = handler.handle(call, env)
                context.record_step(call.step_name, output)
                emitter.emit(RunEventType.STEP_COMPLETED.value, _RUNNER_SOURCE, call.step_name)
                cursor.move_to(RunPosition(state_name, index + 1))
                self._checkpoint(request, RunStatus.RUNNING, context, cursor.position)
            state_name = graph.next_state(state)
            first_index = 0
            cursor.move_to(RunPosition(state_name, 0))
            self._checkpoint(request, RunStatus.RUNNING, context, cursor.position)

    @staticmethod
    def _check_cancelled(request: WorkflowRunRequest) -> None:
        if request.cancel_token.is_cancelled:
            raise WorkflowCancelledError(f"run '{request.run_id}' was cancelled")

    def _finish(
        self,
        request: WorkflowRunRequest,
        machine: RunStateMachine,
        context: ContextStore,
        emitter: RunEventEmitter,
        cursor: RunCursor,
        status: RunStatus,
        message: str,
    ) -> WorkflowRunResult:
        machine.transition_to(status)
        git_changes, warnings = self._finish_git(request, emitter)
        event_type = _TERMINAL_EVENTS[status]
        payload: dict[str, Any] = {"message": message} if message else {}
        emitter.emit(event_type, _RUNNER_SOURCE, payload=payload)
        self._checkpoint(request, status, context, cursor.position)
        return WorkflowRunResult(
            run_id=request.run_id,
            workflow_id=request.definition.workflow_id,
            status=status,
            steps=context.steps_snapshot(),
            error_message=message,
            git_changes=git_changes,
            warnings=warnings,
        )

    @staticmethod
    def _finish_git(
        request: WorkflowRunRequest, emitter: RunEventEmitter
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        git = request.git_transaction
        if git is None:
            return (), ()
        if not git.enabled:
            return (), (git.warning,)
        try:
            report = git.finish()
        except GitError as error:
            _LOG.error("git transaction of run '%s' could not finish: %s", request.run_id, error)
            return (), (str(error),)
        emitter.emit(RunEventType.GIT_CHANGES_RECORDED.value, _RUNNER_SOURCE, payload=report.to_dict())
        return report.changed_files, ()

    @staticmethod
    def _build_emitter(request: WorkflowRunRequest) -> RunEventEmitter:
        publisher = RunEventPublisher()
        for sink in request.sinks:
            publisher.attach(sink)
        factory = RunEventFactory(
            run_id=request.run_id,
            workflow_id=request.definition.workflow_id,
            clock=request.clock,
            id_source=request.id_source,
        )
        return RunEventEmitter(factory, publisher)

    @staticmethod
    def _checkpoint(
        request: WorkflowRunRequest,
        status: RunStatus,
        context: ContextStore,
        position: RunPosition,
    ) -> None:
        request.checkpoint_store.save(
            request.run_id,
            {
                "runId": request.run_id,
                "workflowId": request.definition.workflow_id,
                "status": status.value,
                "inputs": request.inputs,
                "steps": context.steps_snapshot(),
                "position": position.to_dict(),
                "heartbeatAt": request.clock.now_iso(),
            },
        )


_TERMINAL_EVENTS: dict[RunStatus, str] = {
    RunStatus.SUCCEEDED: RunEventType.WORKFLOW_COMPLETED.value,
    RunStatus.FAILED: RunEventType.WORKFLOW_FAILED.value,
    RunStatus.CANCELLED: RunEventType.WORKFLOW_CANCELLED.value,
    RunStatus.TIMED_OUT: RunEventType.WORKFLOW_TIMED_OUT.value,
}
