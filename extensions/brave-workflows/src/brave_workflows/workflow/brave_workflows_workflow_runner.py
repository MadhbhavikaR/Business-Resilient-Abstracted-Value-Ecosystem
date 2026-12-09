"""Executes Serverless Workflow task trees and persists resumable run state."""

from __future__ import annotations

import copy
import logging
from typing import Any

from brave_workflows.git.brave_workflows_git_error import GitError
from brave_workflows.kernel.brave_workflows_budget_exceeded_error import BudgetExceededError
from brave_workflows.kernel.brave_workflows_context_store import ContextStore
from brave_workflows.kernel.brave_workflows_run_event_emitter import RunEventEmitter
from brave_workflows.kernel.brave_workflows_run_event_factory import RunEventFactory
from brave_workflows.kernel.brave_workflows_run_event_publisher import RunEventPublisher
from brave_workflows.kernel.brave_workflows_run_event_type import RunEventType
from brave_workflows.kernel.brave_workflows_run_state_machine import RunStateMachine
from brave_workflows.kernel.brave_workflows_run_status import RunStatus
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_event_port import WorkflowEventPort
from brave_workflows.workflow.brave_workflows_run_port import RunPort
from brave_workflows.workflow.brave_workflows_run_cursor import RunCursor
from brave_workflows.workflow.brave_workflows_run_position import RunPosition
from brave_workflows.workflow.brave_workflows_step_call_builder import StepCallBuilder
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler_registry import StepHandlerRegistry
from brave_workflows.workflow.brave_workflows_task_tree_executor import WorkflowTaskExecutor
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_graph import WorkflowGraph
from brave_workflows.workflow.brave_workflows_workflow_run_request import WorkflowRunRequest
from brave_workflows.workflow.brave_workflows_workflow_run_result import WorkflowRunResult
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError

_RUNNER_SOURCE = "workflow.runner"
_LOG = logging.getLogger(__name__)


class WorkflowRunner:
    """Run a validated workflow using registered operation adapters."""

    def __init__(
        self,
        handlers: StepHandlerRegistry,
        renderer: TemplateRenderer,
        parser: OperationParser,
        event_port: WorkflowEventPort | None = None,
        run_port: RunPort | None = None,
    ) -> None:
        self._handlers = handlers
        self._renderer = renderer
        self._parser = parser
        self._event_port = event_port
        self._run_port = run_port

    def run(self, request: WorkflowRunRequest) -> WorkflowRunResult:
        """Execute or resume a workflow and return its terminal result."""
        machine = RunStateMachine()
        resume = request.resume_point
        context = ContextStore(request.inputs)
        if resume is not None:
            for step_name, output in resume.steps.items():
                context.record_step(step_name, output)

        emitter = self._build_emitter(request)
        env = StepEnvironment(
            emitter=emitter,
            budget=request.budget,
            cancel_token=request.cancel_token,
            event_port=self._event_port,
            run_port=self._run_port,
            authentications=(
                dict((request.definition.raw_document.get("use") or {}).get("authentications", {}))
                if isinstance(request.definition.raw_document, dict)
                and isinstance(request.definition.raw_document.get("use") or {}, dict)
                else {}
            ),
            secrets=request.secrets,
        )
        workflow_id = request.definition.workflow_id
        machine.transition_to(RunStatus.RUNNING)
        workflow_output: Any = None
        payload: dict[str, Any] = {"workflowId": workflow_id}
        event_type = RunEventType.WORKFLOW_RESUMED if resume is not None else RunEventType.WORKFLOW_STARTED
        if resume is not None:
            payload.update(resume.position.to_dict())
        emitter.emit(event_type.value, _RUNNER_SOURCE, payload=payload)

        completed_paths = set(resume.completed_task_paths if resume is not None else ())
        workflow_scope: dict[str, Any] = {
            "inputs": request.inputs,
            "input": request.inputs,
            "runId": request.run_id,
            "steps": context.steps_snapshot(),
            "context": dict(resume.workflow_context.get("context", {})) if resume else {},
            "taskResults": dict(resume.workflow_context.get("taskResults", {})) if resume else {},
            "taskTransitions": dict(resume.workflow_context.get("taskTransitions", {})) if resume else {},
            "eventProgress": dict(resume.workflow_context.get("eventProgress", {})) if resume else {},
            "waitProgress": dict(resume.workflow_context.get("waitProgress", {})) if resume else {},
            "forkProgress": dict(resume.workflow_context.get("forkProgress", {})) if resume else {},
            "runProgress": dict(resume.workflow_context.get("runProgress", {})) if resume else {},
            "operationProgress": dict(resume.workflow_context.get("operationProgress", {})) if resume else {},
            "retryProgress": dict(resume.workflow_context.get("retryProgress", {})) if resume else {},
            "taskDeadlineAt": dict(resume.workflow_context.get("taskDeadlineAt", {})) if resume else {},
            "timeouts": (
                dict((request.definition.raw_document.get("use") or {}).get("timeouts", {}))
                if isinstance(request.definition.raw_document, dict)
                else {}
            ),
            "errors": (
                dict((request.definition.raw_document.get("use") or {}).get("errors", {}))
                if isinstance(request.definition.raw_document, dict)
                else {}
            ),
            "retries": (
                dict((request.definition.raw_document.get("use") or {}).get("retries", {}))
                if isinstance(request.definition.raw_document, dict)
                else {}
            ),
            "workflow": {"definition": request.definition.raw_document},
            "runtime": {"name": "BRAVE", "version": "2.0.0"},
            # Runtime descriptors are host-injected and intentionally excluded from checkpoints.
            "secrets": copy.deepcopy(dict(request.secrets)),
            "authorization": copy.deepcopy(dict(request.authorization)),
        }
        if resume is not None:
            restored_scope = {
                key: value for key, value in resume.workflow_context.items() if key not in {"inputs", "steps"}
            }
            workflow_scope.update(restored_scope)
            workflow_scope["inputs"] = request.inputs
            workflow_scope["input"] = restored_scope.get("input", request.inputs)
            workflow_scope["steps"] = context.steps_snapshot()
            workflow_scope.setdefault("context", {})

        tree_document = request.definition.raw_document
        task_tree_enabled = isinstance(tree_document, dict) and isinstance(tree_document.get("do"), list)
        if task_tree_enabled:
            workflow_input = tree_document.get("input") or {}
            if isinstance(workflow_input, dict) and isinstance(workflow_input.get("schema"), dict):
                workflow_scope["workflowInputSchema"] = workflow_input["schema"]
        if (
            task_tree_enabled
            and resume is not None
            and not resume.completed_task_paths
            and resume.position.state_name is not None
        ):
            task_tree_enabled = False
        cursor = RunCursor(RunPosition(None, 0))
        evaluate_config = tree_document.get("evaluate") if isinstance(tree_document, dict) else None
        try:
            renderer = TemplateRenderer.for_workflow(evaluate_config)
            if task_tree_enabled and resume is None:
                workflow_input = tree_document.get("input") or {}
                if isinstance(workflow_input, dict) and "from" in workflow_input:
                    workflow_scope["input"] = renderer.render(
                        workflow_input["from"],
                        workflow_scope,
                        root=request.inputs,
                        available_variables=("secrets", "workflow", "runtime"),
                    )
        except WorkflowError as error:
            return self._finish(
                request,
                machine,
                context,
                emitter,
                cursor,
                RunStatus.FAILED,
                str(error),
                completed_paths if task_tree_enabled else None,
                workflow_scope if task_tree_enabled else None,
            )
        self._checkpoint(
            request,
            RunStatus.RUNNING,
            context,
            cursor.position,
            completed_paths if task_tree_enabled else None,
            workflow_scope if task_tree_enabled else None,
        )

        git = request.git_transaction
        if git is not None and not git.enabled:
            emitter.emit(RunEventType.GIT_DISABLED.value, _RUNNER_SOURCE, payload={"message": git.warning})

        def on_step_started(name: str, operation: str) -> None:
            emitter.emit(
                RunEventType.STEP_STARTED.value,
                _RUNNER_SOURCE,
                name,
                {"taskName": name, "taskKind": operation},
            )

        def on_step_completed(name: str) -> None:
            emitter.emit(RunEventType.STEP_COMPLETED.value, _RUNNER_SOURCE, name)

        def on_task_checkpoint(path: str, snapshot: dict[str, Any]) -> None:
            fork_progress = snapshot.get("forkProgress", {})
            is_branch_checkpoint = any(path.startswith(f"{fork_path}/fork/") for fork_path in fork_progress)
            run_progress = snapshot.get("runProgress", {}).get(path, {})
            is_starting_run = run_progress.get("status") == "starting"
            is_awaited_run_checkpoint = (
                isinstance(run_progress, dict)
                and run_progress.get("mode") == "awaited"
                and run_progress.get("status") in {"dispatching", "completed"}
                and path not in snapshot.get("taskResults", {})
            )
            operation_progress = snapshot.get("operationProgress", {}).get(path, {})
            is_call_dispatch_checkpoint = (
                isinstance(operation_progress, dict)
                and operation_progress.get("status") in {"dispatching", "completed"}
                and path not in snapshot.get("taskResults", {})
            )
            event_progress = snapshot.get("eventProgress", {}).get(path, {})
            is_emit_dispatch_checkpoint = (
                isinstance(event_progress, dict)
                and event_progress.get("status") in {"dispatching", "completed"}
                and path not in snapshot.get("taskResults", {})
            )
            is_retry_checkpoint = "/retry/" in path
            is_runtime_checkpoint = path == "workflow/timeout" or path.endswith("/timeout/deadline")
            if (
                path not in snapshot.get("waitProgress", {})
                and not is_branch_checkpoint
                and not is_starting_run
                and not is_awaited_run_checkpoint
                and not is_call_dispatch_checkpoint
                and not is_emit_dispatch_checkpoint
                and not is_retry_checkpoint
                and not is_runtime_checkpoint
            ):
                completed_paths.add(path)
            workflow_input = workflow_scope.get("input", request.inputs)
            workflow_scope.update(snapshot)
            if "/" in path:
                # Nested task snapshots carry lexical task input, not the workflow input.
                workflow_scope["input"] = workflow_input
            workflow_scope["inputs"] = request.inputs
            for step_name, output in snapshot["steps"].items():
                context.record_step(step_name, output)
            self._checkpoint(
                request,
                RunStatus.RUNNING,
                context,
                cursor.position,
                completed_paths,
                workflow_scope,
            )

        try:
            if git is not None and git.enabled:
                git.begin()
            if task_tree_enabled:
                executor = WorkflowTaskExecutor(
                    handlers=self._handlers,
                    renderer=renderer,
                    parser=self._parser,
                    environment=env,
                    on_checkpoint=on_task_checkpoint,
                    on_step_started=on_step_started,
                    on_step_completed=on_step_completed,
                    completed_paths=completed_paths,
                )
                # Validate the restored journal before allowing the host to terminate
                # processes. Invalid checkpoint data must never drive orphan cleanup.
                executor.reconcile_run_progress(workflow_scope)
                executor.cleanup_orphaned_runs(workflow_scope)
                executor.execute(tree_document["do"], workflow_scope)
                for step_name, output in workflow_scope["steps"].items():
                    context.record_step(step_name, output)
                workflow_output = workflow_scope.get("input", request.inputs)
                output_config = tree_document.get("output") or {}
                if isinstance(output_config, dict) and "as" in output_config:
                    output_scope = dict(workflow_scope)
                    output_scope["output"] = workflow_output
                    workflow_output = renderer.render(
                        output_config["as"],
                        output_scope,
                        root=workflow_output,
                        available_variables=("context", "workflow", "runtime"),
                    )
                if isinstance(output_config, dict) and isinstance(output_config.get("schema"), dict):
                    WorkflowTaskExecutor._validate_schema(
                        workflow_output, output_config["schema"], "workflow output"
                    )
                workflow_scope["output"] = workflow_output
            else:
                graph = WorkflowGraph(request.definition)
                builder = StepCallBuilder(graph, renderer, self._parser)
                legacy_cursor = RunCursor(
                    RunPosition(graph.start_state, 0) if resume is None else resume.position
                )
                self._walk(graph, builder, env, request, context, emitter, legacy_cursor)
                cursor = legacy_cursor
                completed_paths = set()
        except WorkflowCancelledError as error:
            self._cancel_run_processes(request.run_id, str(error))
            return self._finish(
                request,
                machine,
                context,
                emitter,
                cursor,
                RunStatus.CANCELLED,
                str(error),
                completed_paths if task_tree_enabled else None,
                workflow_scope if task_tree_enabled else None,
            )
        except WorkflowTimeoutError as error:
            self._cancel_run_processes(request.run_id, str(error))
            return self._finish(
                request,
                machine,
                context,
                emitter,
                cursor,
                RunStatus.TIMED_OUT,
                str(error),
                completed_paths if task_tree_enabled else None,
                workflow_scope if task_tree_enabled else None,
            )
        except (WorkflowError, BudgetExceededError, GitError) as error:
            self._cancel_run_processes(request.run_id, str(error))
            return self._finish(
                request,
                machine,
                context,
                emitter,
                cursor,
                RunStatus.FAILED,
                str(error),
                completed_paths if task_tree_enabled else None,
                workflow_scope if task_tree_enabled else None,
            )
        except Exception as error:
            # Host adapters are extension boundaries. Normalize unexpected adapter
            # failures so a process exception cannot escape the run lifecycle or
            # leave non-awaited child processes running.
            self._cancel_run_processes(request.run_id, str(error))
            return self._finish(
                request,
                machine,
                context,
                emitter,
                cursor,
                RunStatus.FAILED,
                f"workflow runtime adapter failed: {error}",
                completed_paths if task_tree_enabled else None,
                workflow_scope if task_tree_enabled else None,
            )
        return self._finish(
            request,
            machine,
            context,
            emitter,
            cursor,
            RunStatus.SUCCEEDED,
            "",
            completed_paths if task_tree_enabled else None,
            workflow_scope if task_tree_enabled else None,
            workflow_output,
        )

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
        """Compatibility runner for definitions created before raw task retention."""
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
                output = self._handlers.get(call.operation.kind).handle(call, env)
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
        completed_paths: set[str] | None = None,
        workflow_scope: dict[str, Any] | None = None,
        workflow_output: Any = None,
    ) -> WorkflowRunResult:
        machine.transition_to(status)
        git_changes, warnings = self._finish_git(request, emitter)
        terminal_payload = {"message": message} if message else {}
        emitter.emit(_TERMINAL_EVENTS[status], _RUNNER_SOURCE, payload=terminal_payload)
        self._checkpoint(request, status, context, cursor.position, completed_paths, workflow_scope)
        return WorkflowRunResult(
            run_id=request.run_id,
            workflow_id=request.definition.workflow_id,
            status=status,
            steps=context.steps_snapshot(),
            output=workflow_output,
            error_message=message,
            git_changes=git_changes,
            warnings=warnings,
        )

    def _cancel_run_processes(self, run_id: str, reason: str) -> None:
        """Stop host processes when the workflow cannot complete normally."""
        if self._run_port is None:
            return
        try:
            self._run_port.cancel_run(run_id, reason)
        except Exception as error:
            _LOG.error("host could not cancel processes for run '%s': %s", run_id, error)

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
        completed_paths: set[str] | None = None,
        workflow_scope: dict[str, Any] | None = None,
    ) -> None:
        checkpoint: dict[str, Any] = {
            "runId": request.run_id,
            "workflowId": request.definition.workflow_id,
            "status": status.value,
            "inputs": request.inputs,
            "steps": context.steps_snapshot(),
            "position": position.to_dict(),
            "heartbeatAt": request.clock.now_iso(),
        }
        if completed_paths is not None:
            checkpoint["completedTaskPaths"] = sorted(completed_paths)
        if workflow_scope is not None:
            checkpoint["workflowContext"] = {
                "input": workflow_scope.get("input"),
                "context": workflow_scope.get("context", {}),
                "taskResults": workflow_scope.get("taskResults", {}),
                "taskTransitions": workflow_scope.get("taskTransitions", {}),
                "eventProgress": workflow_scope.get("eventProgress", {}),
                "waitProgress": workflow_scope.get("waitProgress", {}),
                "forkProgress": workflow_scope.get("forkProgress", {}),
                "runProgress": workflow_scope.get("runProgress", {}),
                "retryProgress": workflow_scope.get("retryProgress", {}),
            }
        request.checkpoint_store.save(request.run_id, checkpoint)


_TERMINAL_EVENTS: dict[RunStatus, str] = {
    RunStatus.SUCCEEDED: RunEventType.WORKFLOW_COMPLETED.value,
    RunStatus.FAILED: RunEventType.WORKFLOW_FAILED.value,
    RunStatus.CANCELLED: RunEventType.WORKFLOW_CANCELLED.value,
    RunStatus.TIMED_OUT: RunEventType.WORKFLOW_TIMED_OUT.value,
}
