"""Recursive executor for Serverless Workflow 1.0 task trees.

This module owns task-tree traversal and task scopes. Call implementations stay
behind StepHandler ports. Completed task paths and the workflow context are
checkpointed after each task so a restarted run can skip completed work.
"""

from __future__ import annotations

import calendar
import copy
import math
import random
import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from concurrent.futures import FIRST_COMPLETED, FIRST_EXCEPTION, Future, ThreadPoolExecutor, wait
from collections.abc import Callable
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_run_port import ProcessHandle, ProcessResult
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment
from brave_workflows.workflow.brave_workflows_step_handler_registry import StepHandlerRegistry
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_cancelled_error import WorkflowCancelledError
from brave_workflows.workflow.brave_workflows_workflow_timeout_error import WorkflowTimeoutError

Checkpoint = Callable[[str, dict[str, Any]], None]
StepStarted = Callable[[str, str], None]
StepCompleted = Callable[[str], None]

_CONTINUE = "continue"
_EXIT = "exit"
_END = "end"


class WorkflowTaskExecutor:
    """Execute named tasks recursively with isolated lexical task scopes."""

    def __init__(
        self,
        handlers: StepHandlerRegistry,
        renderer: TemplateRenderer,
        parser: OperationParser,
        environment: StepEnvironment,
        on_checkpoint: Checkpoint,
        on_step_started: StepStarted,
        on_step_completed: StepCompleted,
        completed_paths: set[str] | None = None,
    ) -> None:
        self._handlers = handlers
        self._renderer = renderer
        self._parser = parser
        self._environment = environment
        self._on_checkpoint = on_checkpoint
        self._on_step_started = on_step_started
        self._on_step_completed = on_step_completed
        self._completed_paths = set(completed_paths or ())

    @property
    def completed_paths(self) -> set[str]:
        """Return completed task paths for checkpoint persistence."""
        return set(self._completed_paths)

    def execute(
        self, tasks: Any, scope: dict[str, Any], prefix: str = "", *, single_task_path: bool = False
    ) -> str:
        """Execute a named task list; return continue, exit, or end."""
        if not isinstance(tasks, list):
            raise WorkflowError("task list must be an array of named task objects")
        if not prefix and isinstance(scope.get("workflowInputSchema"), dict):
            self._validate_schema(scope.get("input"), scope["workflowInputSchema"], "workflow input")
        if not prefix and scope.get("_deadline") is None:
            workflow = scope.get("workflow", {}).get("definition", {})
            workflow_timeout = workflow.get("timeout") if isinstance(workflow, dict) else None
            persisted_deadline = scope.get("workflowDeadlineAt")
            if workflow_timeout is None:
                if persisted_deadline is not None:
                    raise WorkflowError("restored workflow deadline exists but the workflow has no timeout")
            elif persisted_deadline is None:
                monotonic_deadline = self._task_deadline("workflow", {"timeout": workflow_timeout}, scope)
                if monotonic_deadline is not None:
                    scope["workflowDeadlineAt"] = time.time() + max(
                        0.0, monotonic_deadline - time.monotonic()
                    )
                    scope["_deadline"] = monotonic_deadline
                    self._on_checkpoint("workflow/timeout", self._snapshot_scope(scope))
            else:
                if (
                    isinstance(persisted_deadline, bool)
                    or not isinstance(persisted_deadline, (int, float))
                    or not math.isfinite(persisted_deadline)
                ):
                    raise WorkflowError("restored workflow deadline is invalid")
                remaining = max(0.0, float(persisted_deadline) - time.time())
                scope["_deadline"] = time.monotonic() + remaining
                self._on_checkpoint("workflow/timeout", self._snapshot_scope(scope))
        names: list[str] = []
        for item in tasks:
            if not isinstance(item, dict) or len(item) != 1:
                raise WorkflowError("each task list item must contain exactly one named task")
            names.append(str(next(iter(item))))
        if len(names) != len(set(names)):
            raise WorkflowError(f"task list contains duplicate task names: {names!r}")

        index = 0
        while index < len(tasks):
            if self._environment.cancel_token.is_cancelled:
                raise WorkflowCancelledError("workflow run was cancelled")
            self._check_deadline("task list", scope)
            item = tasks[index]
            name, body = next(iter(item.items()))
            path = (
                prefix
                if single_task_path and len(tasks) == 1
                else (f"{prefix}/{index}" if prefix else str(index))
            )
            if path in self._completed_paths:
                completed_output = copy.deepcopy(scope["taskResults"].get(path))
                scope.setdefault("task", {})["output"] = copy.deepcopy(completed_output)
                scope["input"] = copy.deepcopy(completed_output)
                transition = scope["taskTransitions"].get(path)
                if transition is not None:
                    target_index = int(transition.rsplit("/", 1)[-1])
                    if transition in self._completed_paths:
                        del scope["taskTransitions"][path]
                        self._on_checkpoint(path, self._snapshot_scope(scope))
                    index = target_index
                    continue
                self._consume_target_transitions(path, scope)
                index += 1
                continue
            self._environment.budget.spend_transition()
            if not isinstance(body, dict):
                raise WorkflowError(f"task '{name}' definition must be an object")
            task_scope = self._task_scope(scope, name, path)
            task_scope["_deadline"] = self._task_deadline(name, body, scope, path)
            self._check_deadline(name, task_scope)
            raw_input = copy.deepcopy(scope.get("input", scope["inputs"]))
            task_scope["input"] = copy.deepcopy(raw_input)
            task_scope["task"]["input"] = copy.deepcopy(raw_input)
            input_config = body.get("input") or {}
            if isinstance(input_config, dict) and "from" in input_config:
                task_input = self._renderer.render(
                    input_config["from"],
                    task_scope,
                    root=raw_input,
                    available_variables=("context", "secrets", "task", "workflow", "runtime"),
                )
            else:
                task_input = raw_input
            if isinstance(input_config, dict) and isinstance(input_config.get("schema"), dict):
                self._validate_schema(task_input, input_config["schema"], f"task '{name}' input")
            task_scope["input"] = copy.deepcopy(task_input)
            task_scope["task"]["input"] = copy.deepcopy(task_input)
            if not self._condition(body.get("if"), task_scope):
                self._apply_output_and_export(name, body, task_input, task_scope)
                skipped_output = body.get("output") or {}
                if isinstance(skipped_output, dict) and isinstance(skipped_output.get("schema"), dict):
                    self._validate_schema(
                        task_scope["task"].get("output"),
                        skipped_output["schema"],
                        f"task '{name}' output",
                    )
                self._check_deadline(name, task_scope)
                self._complete(path, name, task_input, task_scope)
                scope["input"] = copy.deepcopy(task_scope["task"].get("output"))
                scope.setdefault("task", {})["output"] = copy.deepcopy(task_scope["task"].get("output"))
                self._consume_target_transitions(path, task_scope)
                index += 1
                continue

            task_kind = self._task_kind(body)
            operation_label = (
                self._parser.parse(str(body["call"])).kind.value if task_kind == "call" else task_kind
            )
            is_composite = task_kind in {"do", "for", "fork", "try", "switch"}
            task_scope["task"]["composite"] = is_composite
            if not is_composite:
                self._on_step_started(name, operation_label)
            output, directive = self._execute_task(name, body, task_scope, path)
            self._check_deadline(name, task_scope)
            self._apply_output_and_export(name, body, output, task_scope)
            output_config = body.get("output") or {}
            if isinstance(output_config, dict) and isinstance(output_config.get("schema"), dict):
                self._validate_schema(
                    task_scope["task"].get("output"), output_config["schema"], f"task '{name}' output"
                )
            self._complete(path, name, output, task_scope)
            self._consume_target_transitions(path, task_scope)
            scope["input"] = copy.deepcopy(task_scope["task"].get("output"))
            scope.setdefault("task", {})["output"] = copy.deepcopy(task_scope["task"].get("output"))

            if directive == _END:
                return _END
            if directive == _EXIT:
                return _EXIT
            if directive not in {None, "", _CONTINUE}:
                target = str(directive)
                if target not in names:
                    raise WorkflowError(f"task '{name}' flow directive references unknown task '{target}'")
                target_index = names.index(target)
                target_path = f"{prefix}/{target_index}" if prefix else str(target_index)
                if target_index <= index:
                    self._completed_paths = {
                        completed
                        for completed in self._completed_paths
                        if completed != target_path and not completed.startswith(target_path + "/")
                    }
                    for completed in tuple(scope["taskResults"]):
                        if completed == target_path or completed.startswith(target_path + "/"):
                            del scope["taskResults"][completed]
                if target_path != path:
                    scope["taskTransitions"][path] = target_path
                    self._on_checkpoint(path, self._snapshot_scope(scope))
                index = target_index
                continue
            index += 1
        return _CONTINUE

    @staticmethod
    def _validate_iteration_variable_names(name: str, item_name: str, index_name: str) -> None:
        """Reject loop bindings that cannot be represented safely as jq variables."""
        reserved = {
            "authorization",
            "context",
            "input",
            "output",
            "runtime",
            "secrets",
            "task",
            "workflow",
        }
        for variable_name in (item_name, index_name):
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", variable_name):
                raise WorkflowError(
                    f"task '{name}' iteration variable '{variable_name}' is not a valid jq variable name"
                )
            if variable_name in reserved:
                raise WorkflowError(
                    f"task '{name}' iteration variable '{variable_name}' conflicts "
                    "with a reserved expression variable"
                )
        if item_name == index_name:
            raise WorkflowError(f"task '{name}' for.each and for.at must use distinct variable names")

    def _execute_task(
        self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str
    ) -> tuple[Any, str | None]:
        kind = self._task_kind(task)
        directive: str | None = None

        if kind == "call":
            operation_name = task["call"]
            if not isinstance(operation_name, str):
                raise WorkflowError(f"task '{name}' call target must be a string")
            arguments = self._render_task_definition(task.get("with", {}), scope)
            if not isinstance(arguments, dict):
                raise WorkflowError(f"task '{name}' with must evaluate to an object")
            operation = self._parser.parse(operation_name)
            run_id = scope.get("runId")
            if not isinstance(run_id, str) or not run_id:
                raise WorkflowError("workflow run id is required to dispatch a standard call")
            idempotency_key = f"{run_id}:{path}"
            progress_map = scope.setdefault("operationProgress", {})
            progress = progress_map.get(path)
            if progress is not None:
                if (
                    not isinstance(progress, dict)
                    or progress.get("idempotencyKey") != idempotency_key
                    or progress.get("status") not in {"dispatching", "completed"}
                ):
                    raise WorkflowError(f"task '{name}' restored call progress is invalid")
                if progress["status"] == "completed":
                    if "result" not in progress:
                        raise WorkflowError(f"task '{name}' restored call result is missing")
                    return copy.deepcopy(progress["result"]), self._directive(task)
            else:
                progress = {"idempotencyKey": idempotency_key, "status": "dispatching"}
                progress_map[path] = progress
                self._on_checkpoint(path, self._snapshot_scope(scope))
            call = StepCall(
                step_name=name,
                state_name=name,
                operation=operation,
                arguments=arguments,
                deadline_monotonic=scope.get("_deadline"),
                idempotency_key=idempotency_key,
            )
            output = self._handlers.get(operation.kind).handle(call, self._environment)
            progress["status"] = "completed"
            progress["result"] = copy.deepcopy(output)
            self._on_checkpoint(path, self._snapshot_scope(scope))
            return output, self._directive(task)

        if kind == "do":
            directive = self.execute(task["do"], scope, f"{path}/do")
            if directive == _EXIT:
                directive = _CONTINUE
            return scope.get("task", {}).get("output"), self._directive(task) or directive

        if kind == "set":
            values = self._render_task_definition(task["set"], scope)
            if not isinstance(values, dict):
                raise WorkflowError(f"task '{name}' set must evaluate to an object")
            scope["context"].update(copy.deepcopy(values))
            return copy.deepcopy(values), self._directive(task)

        if kind == "switch":
            for case_item in task["switch"]:
                _case_name, case = next(iter(case_item.items()))
                condition = case.get("when")
                if condition is None or self._condition(condition, scope):
                    directive = str(case.get("then", _CONTINUE))
                    break
            return None, self._directive(task) or directive

        if kind == "run":
            return self._execute_run(name, task, scope, path), self._directive(task)

        if kind == "emit":
            return self._execute_emit(name, task, scope, path), self._directive(task)

        if kind == "listen":
            return self._execute_listen(name, task, scope, path), self._directive(task)

        if kind == "fork":
            return self._execute_fork(name, task, scope, path), self._directive(task)

        if kind == "for":
            config = task["for"]
            each_name = str(config.get("each", "item"))
            index_name = str(config.get("at", "index"))
            self._validate_iteration_variable_names(name, each_name, index_name)
            values = self._render_task_definition(config["in"], scope)
            if not isinstance(values, list):
                raise WorkflowError(f"task '{name}' for.in must evaluate to an array")
            results: list[Any] = []
            for loop_index, value in enumerate(values):
                loop_scope = self._task_scope(scope, name, f"{path}/i{loop_index}")
                loop_scope[each_name] = value
                loop_scope[index_name] = loop_index
                loop_scope["_expressionVariables"] = tuple(
                    dict.fromkeys((*loop_scope.get("_expressionVariables", ()), each_name, index_name))
                )
                loop_scope["input"] = copy.deepcopy(value)
                loop_scope["task"]["input"] = copy.deepcopy(value)
                while_condition = task.get("while")
                if while_condition is not None and not self._condition(while_condition, loop_scope):
                    break
                iteration_prefix = f"{path}/i{loop_index}/do"
                loop_directive = self.execute(task["do"], loop_scope, iteration_prefix)
                results.append(copy.deepcopy(loop_scope.get("task", {}).get("output")))
                if loop_directive == _END:
                    return results, _END
                if loop_directive == _EXIT:
                    break
            return results, self._directive(task)

        if kind == "try":
            retry_progress = scope.get("retryProgress", {})
            restored_state = retry_progress.get(path) if isinstance(retry_progress, dict) else None
            restored_error: WorkflowError | None = None
            if restored_state is not None:
                if not isinstance(restored_state, dict):
                    raise WorkflowError(f"task '{name}' restored retry progress is invalid") from None
                restored_count = restored_state.get("retryCount")
                retry_started = restored_state.get("startedAt")
                restored_deadline = restored_state.get("nextRetryAt")
                if (
                    isinstance(restored_count, bool)
                    or not isinstance(restored_count, int)
                    or restored_count < 0
                    or isinstance(retry_started, bool)
                    or not isinstance(retry_started, (int, float))
                    or not math.isfinite(retry_started)
                    or (
                        restored_deadline is not None
                        and (
                            isinstance(restored_deadline, bool)
                            or not isinstance(restored_deadline, (int, float))
                            or not math.isfinite(restored_deadline)
                        )
                    )
                ):
                    raise WorkflowError(
                        f"task '{name}' restored retry progress has invalid counters or deadlines"
                    )
                last_error = restored_state.get("lastError")
                if last_error is not None:
                    restored_error = self._restore_problem_details(
                        last_error, f"task '{name}' restored retry error"
                    )
                elif restored_deadline is not None:
                    raise WorkflowError(f"task '{name}' restored retry deadline has no persisted error")
                if restored_deadline is not None:
                    self._wait_for_retry_until(float(restored_deadline), name, scope)
                    restored_state["nextRetryAt"] = None
                    self._checkpoint_retry_progress(path, scope)
                catch_config = task.get("catch", {})
                retry_policy = self._resolve_retry_policy(catch_config.get("retry"), scope)
                retry_limit = retry_policy.get("limit", {}) if retry_policy is not None else {}
                retry_duration_expired = (
                    restored_error is not None
                    and isinstance(retry_limit, dict)
                    and retry_limit.get("duration") is not None
                    and time.time() - retry_started >= self._duration_seconds(retry_limit["duration"])
                )
                if not retry_duration_expired:
                    restored_error = None
            try:
                if restored_error is not None:
                    raise restored_error
                directive = self.execute(task["try"], scope, f"{path}/try")
                self._clear_retry_progress(path, scope)
            except WorkflowCancelledError:
                raise
            except WorkflowError as error:
                catch = task.get("catch", {})
                error_name = str(catch.get("as", "error"))
                previous_variables = tuple(scope.get("_expressionVariables", ()))
                scope["_expressionVariables"] = tuple(dict.fromkeys((*previous_variables, error_name)))
                retry_progress = scope.setdefault("retryProgress", {})
                state = retry_progress.get(path)
                if state is None:
                    state = {"retryCount": 0, "startedAt": time.time(), "nextRetryAt": None}
                    retry_progress[path] = state
                    self._checkpoint_retry_progress(path, scope)
                if not isinstance(state, dict):
                    raise WorkflowError(f"task '{name}' restored retry progress is invalid") from None
                state["lastError"] = error.to_problem_details()
                retry_count = state.get("retryCount", 0)
                retry_started = state.get("startedAt")
                if (
                    isinstance(retry_count, bool)
                    or not isinstance(retry_count, int)
                    or retry_count < 0
                    or isinstance(retry_started, bool)
                    or not isinstance(retry_started, (int, float))
                ):
                    raise WorkflowError(
                        f"task '{name}' restored retry progress has invalid counters"
                    ) from None
                try:
                    retry_policy = self._resolve_retry_policy(catch.get("retry"), scope)
                    while True:
                        scope[error_name] = error.to_problem_details()
                        if not self._matches_error_filter(catch.get("errors"), error):
                            self._clear_retry_progress(path, scope)
                            raise error
                        when = catch.get("when")
                        except_when = catch.get("exceptWhen")
                        if when is not None and not self._condition(when, scope, (error_name,)):
                            self._clear_retry_progress(path, scope)
                            raise error
                        if except_when is not None and self._condition(except_when, scope, (error_name,)):
                            self._clear_retry_progress(path, scope)
                            raise error
                        if retry_policy is None or not self._retry_allowed(
                            retry_policy, scope, error_name, retry_count, retry_started
                        ):
                            break
                        next_retry_at = state.get("nextRetryAt")
                        if next_retry_at is None:
                            retry_count += 1
                            delay = self._retry_delay(retry_policy, retry_count)
                            retry_limit = retry_policy.get("limit", {})
                            retry_duration = (
                                self._duration_seconds(retry_limit["duration"])
                                if isinstance(retry_limit, dict) and "duration" in retry_limit
                                else None
                            )
                            if (
                                retry_duration is not None
                                and time.time() - retry_started + delay > retry_duration
                            ):
                                break
                            next_retry_at = time.time() + delay
                            state.update(retryCount=retry_count, nextRetryAt=next_retry_at)
                            self._checkpoint_retry_progress(path, scope)
                        elif isinstance(next_retry_at, bool) or not isinstance(next_retry_at, (int, float)):
                            raise WorkflowError(f"task '{name}' restored retry deadline is invalid")
                        self._wait_for_retry_until(float(next_retry_at), name, scope)
                        state["nextRetryAt"] = None
                        self._checkpoint_retry_progress(path, scope)
                        attempt_duration = self._retry_attempt_duration(retry_policy)
                        parent_deadline = scope.get("_deadline")
                        if attempt_duration is not None:
                            attempt_deadline = time.monotonic() + attempt_duration
                            scope["_deadline"] = (
                                attempt_deadline
                                if parent_deadline is None
                                else min(parent_deadline, attempt_deadline)
                            )
                        try:
                            directive = self.execute(task["try"], scope, f"{path}/try")
                            error = None
                            break
                        except WorkflowCancelledError:
                            raise
                        except WorkflowError as retry_error:
                            error = retry_error
                            state = retry_progress[path]
                            state["lastError"] = retry_error.to_problem_details()
                            self._checkpoint_retry_progress(path, scope)
                        finally:
                            if attempt_duration is not None:
                                if parent_deadline is None:
                                    scope.pop("_deadline", None)
                                else:
                                    scope["_deadline"] = parent_deadline
                    self._clear_retry_progress(path, scope)
                    if error is not None:
                        catch_tasks = catch.get("do")
                        if catch_tasks is None:
                            raise error
                        directive = self.execute(catch_tasks, scope, f"{path}/catch")
                finally:
                    if previous_variables:
                        scope["_expressionVariables"] = previous_variables
                    else:
                        scope.pop("_expressionVariables", None)
            if directive == _EXIT:
                directive = _CONTINUE
            return scope.get("task", {}).get("output"), self._directive(task) or directive

        if kind == "raise":
            error_definition = task["raise"].get("error", {})
            if isinstance(error_definition, str):
                errors = scope.get("errors", {})
                if not isinstance(errors, dict) or error_definition not in errors:
                    raise WorkflowError(f"task '{name}' references unknown error '{error_definition}'")
                error_definition = errors[error_definition]
            error_definition = self._render_task_definition(error_definition, scope)
            if not isinstance(error_definition, dict):
                raise WorkflowError(f"task '{name}' raise.error must resolve to an error object")
            error_type = error_definition.get("type")
            status = error_definition.get("status")
            title = error_definition.get("title")
            detail = error_definition.get("detail")
            instance = error_definition.get("instance", scope.get("_taskPointer"))
            if (
                not isinstance(error_type, str)
                or not error_type
                or isinstance(status, bool)
                or not isinstance(status, int)
                or not 100 <= status <= 599
                or (title is not None and not isinstance(title, str))
                or (detail is not None and not isinstance(detail, str))
                or not isinstance(instance, str)
                or re.fullmatch(r"(?:/(?:[^~/]|~[01])*)*", instance) is None
            ):
                raise WorkflowError(
                    f"task '{name}' raise.error has invalid Problem Details fields "
                    "(status must be an HTTP status and instance must be a JSON Pointer)"
                )
            detail = detail or title or "workflow task raised"
            raise WorkflowError(
                f"workflow task '{name}' raised: {detail}",
                error_type=error_type,
                status=status,
                title=title,
                detail=detail,
                instance=instance,
            )

        if kind == "wait":
            progress_map = scope.setdefault("waitProgress", {})
            progress = progress_map.get(path)
            if progress is None:
                deadline_at = datetime.now(timezone.utc) + timedelta(
                    seconds=self._duration_seconds(task["wait"])
                )
                progress = {"deadlineAt": deadline_at.isoformat()}
                progress_map[path] = progress
                self._on_checkpoint(path, self._snapshot_scope(scope))
            if not isinstance(progress, dict) or not isinstance(progress.get("deadlineAt"), str):
                raise WorkflowError(f"task '{name}' restored wait progress is invalid")
            try:
                deadline_at = datetime.fromisoformat(progress["deadlineAt"])
            except ValueError as error:
                raise WorkflowError(f"task '{name}' restored wait deadline is invalid") from error
            if deadline_at.tzinfo is None:
                raise WorkflowError(f"task '{name}' restored wait deadline must include a timezone")
            while True:
                if self._environment.cancel_token.is_cancelled:
                    raise WorkflowCancelledError("workflow run was cancelled")
                self._check_deadline(name, scope)
                remaining = (deadline_at - datetime.now(timezone.utc)).total_seconds()
                if remaining <= 0:
                    break
                time.sleep(min(remaining, 0.1))
            del progress_map[path]
            return None, self._directive(task)

        # These tasks need external runtime ports and lifecycle contracts; do
        # not silently treat them as successful no-ops.
        raise WorkflowError(f"task '{name}' uses '{kind}', which requires a configured runtime adapter")

    def cleanup_orphaned_runs(self, scope: dict[str, Any]) -> None:
        """Ask the host to terminate processes that the checkpoint does not own."""
        port = self._environment.run_port
        if port is None:
            if scope.get("runProgress"):
                raise WorkflowError(
                    "checkpoint contains asynchronous run tasks but no host run port is configured"
                )
            return
        progress_map = scope.setdefault("runProgress", {})
        active_keys: set[str] = set()
        for path, progress in progress_map.items():
            if not isinstance(progress, dict):
                raise WorkflowError(f"restored run progress for task '{path}' is invalid")
            if progress.get("mode") == "awaited":
                continue
            key = progress.get("idempotencyKey")
            if not isinstance(key, str) or not key:
                raise WorkflowError(f"restored run progress for task '{path}' has no idempotencyKey")
            active_keys.add(key)
        port.cleanup_orphans(str(scope["runId"]), active_keys)

    def reconcile_run_progress(self, scope: dict[str, Any]) -> None:
        """Refresh host process state for asynchronous run tasks after restart."""
        progress_map = scope.setdefault("runProgress", {})
        port = self._environment.run_port
        if progress_map and port is None:
            raise WorkflowError(
                "checkpoint contains asynchronous run tasks but no host run port is configured"
            )
        for path, progress in list(progress_map.items()):
            if not isinstance(path, str) or not path or not isinstance(progress, dict):
                raise WorkflowError(f"restored run progress for task '{path}' is invalid")
            status = progress.get("status")
            expected_key = f"{scope['runId']}:{path}"
            if progress.get("idempotencyKey") != expected_key:
                raise WorkflowError(f"restored run progress for task '{path}' has an invalid idempotencyKey")
            if progress.get("mode") == "awaited":
                if status == "dispatching":
                    if "processId" in progress or "result" in progress:
                        raise WorkflowError(
                            f"restored dispatching awaited run task '{path}' has unexpected process state"
                        )
                    continue
                if status == "completed":
                    completed_result = progress.get("result")
                    if (
                        not isinstance(completed_result, dict)
                        or not isinstance(completed_result.get("stdout"), str)
                        or not isinstance(completed_result.get("stderr"), str)
                        or isinstance(completed_result.get("code"), bool)
                        or not isinstance(completed_result.get("code"), int)
                        or "processId" in progress
                    ):
                        raise WorkflowError(
                            f"restored completed awaited run task '{path}' has an invalid result"
                        )
                    continue
                raise WorkflowError(f"restored awaited run progress for task '{path}' is invalid")
            if status not in {"starting", "running", "completed"}:
                raise WorkflowError(f"restored run progress for task '{path}' is invalid")
            process_id = progress.get("processId")
            if status == "starting":
                if process_id is not None:
                    raise WorkflowError(f"restored starting run task '{path}' must not have a processId")
                continue
            if not isinstance(process_id, str) or not process_id:
                raise WorkflowError(f"restored run progress for task '{path}' has no processId")
            if status == "completed":
                completed_result = progress.get("result")
                if (
                    not isinstance(completed_result, dict)
                    or not isinstance(completed_result.get("stdout"), str)
                    or not isinstance(completed_result.get("stderr"), str)
                    or isinstance(completed_result.get("code"), bool)
                    or not isinstance(completed_result.get("code"), int)
                ):
                    raise WorkflowError(f"restored completed run task '{path}' has an invalid result")
                continue
            process_status = port.get_status(process_id)
            if process_status.status == "running":
                continue
            if process_status.status == "completed":
                result = process_status.result
                if (
                    not isinstance(result, ProcessResult)
                    or not isinstance(result.stdout, str)
                    or not isinstance(result.stderr, str)
                    or isinstance(result.code, bool)
                    or not isinstance(result.code, int)
                ):
                    raise WorkflowError(f"run port returned an invalid result for process '{process_id}'")
                progress["status"] = "completed"
                progress["result"] = {"stdout": result.stdout, "stderr": result.stderr, "code": result.code}
                self._on_checkpoint(path, self._snapshot_scope(scope))
                continue
            if process_status.status in {"failed", "expired", "missing"}:
                detail = process_status.error or process_status.status
                raise WorkflowError(
                    f"process '{process_id}' is {process_status.status}: {detail}"
                )
            raise WorkflowError(
                f"run port returned unsupported status {process_status.status!r} "
                f"for process '{process_id}'"
            )

    def _execute_run(self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str) -> Any:
        """Delegate process execution to a host-controlled run adapter."""
        port = self._environment.run_port
        if port is None:
            raise WorkflowError(f"task '{name}' uses run but no host run port is configured")
        configuration = self._render_task_definition(task.get("run", {}), scope)
        if not isinstance(configuration, dict):
            raise WorkflowError(f"task '{name}' run configuration must evaluate to an object")
        return_type = configuration.get("return", "stdout")
        if not isinstance(return_type, str) or return_type not in {
            "stdout",
            "stderr",
            "code",
            "all",
            "none",
        }:
            raise WorkflowError(f"task '{name}' has unsupported run.return value {return_type!r}")
        if configuration.get("await", True) is False:
            progress_map = scope.setdefault("runProgress", {})
            progress = progress_map.get(path)
            idempotency_key = f"{scope['runId']}:{path}"
            if progress is None:
                progress = {"status": "starting", "idempotencyKey": idempotency_key}
                progress_map[path] = progress
                self._on_checkpoint(path, self._snapshot_scope(scope))
            elif progress.get("idempotencyKey") != idempotency_key:
                raise WorkflowError(f"task '{name}' restored an invalid asynchronous run idempotency key")
            if progress.get("status") == "starting":
                handle = port.start(configuration, idempotency_key)
                if (
                    not isinstance(handle, ProcessHandle)
                    or not isinstance(handle.process_id, str)
                    or not handle.process_id
                ):
                    raise WorkflowError(
                        f"run port for task '{name}' must return a ProcessHandle with a process_id"
                    )
                deadline = scope.get("_deadline")
                if deadline is not None:
                    remaining = max(0.0, deadline - time.monotonic())
                    expires_at = datetime.now(timezone.utc) + timedelta(seconds=remaining)
                    port.set_expiry(handle.process_id, expires_at.isoformat())
                progress["processId"] = handle.process_id
                progress["status"] = "running"
                self._on_checkpoint(path, self._snapshot_scope(scope))
            elif progress.get("status") not in {"running", "completed"}:
                raise WorkflowError(f"task '{name}' restored an invalid asynchronous run state")
            return None
        progress_map = scope.setdefault("runProgress", {})
        progress = progress_map.get(path)
        idempotency_key = f"{scope['runId']}:{path}"
        if progress is not None:
            if (
                not isinstance(progress, dict)
                or progress.get("mode") != "awaited"
                or progress.get("idempotencyKey") != idempotency_key
                or progress.get("status") not in {"dispatching", "completed"}
            ):
                raise WorkflowError(f"task '{name}' restored awaited run progress is invalid")
            if progress["status"] == "completed":
                stored = progress.get("result")
                if (
                    not isinstance(stored, dict)
                    or not isinstance(stored.get("stdout"), str)
                    or not isinstance(stored.get("stderr"), str)
                    or isinstance(stored.get("code"), bool)
                    or not isinstance(stored.get("code"), int)
                ):
                    raise WorkflowError(f"task '{name}' restored awaited run result is invalid")
                result = ProcessResult(stored["stdout"], stored["stderr"], stored["code"])
                return self._run_return_value(name, result, return_type)
        else:
            progress = {
                "mode": "awaited",
                "status": "dispatching",
                "idempotencyKey": idempotency_key,
            }
            progress_map[path] = progress
            self._on_checkpoint(path, self._snapshot_scope(scope))
        result = port.execute_idempotent(configuration, idempotency_key)
        if (
            not isinstance(result, ProcessResult)
            or not isinstance(result.stdout, str)
            or not isinstance(result.stderr, str)
            or isinstance(result.code, bool)
            or not isinstance(result.code, int)
        ):
            raise WorkflowError(
                f"run port for task '{name}' must return ProcessResult with string stdout/stderr "
                "and integer code"
            )
        progress["status"] = "completed"
        progress["result"] = {"stdout": result.stdout, "stderr": result.stderr, "code": result.code}
        self._on_checkpoint(path, self._snapshot_scope(scope))
        return self._run_return_value(name, result, return_type)

    @staticmethod
    def _run_return_value(name: str, result: ProcessResult, return_type: str) -> Any:
        if return_type == "stdout":
            return result.stdout
        if return_type == "stderr":
            return result.stderr
        if return_type == "code":
            return result.code
        if return_type == "all":
            return {"stdout": result.stdout, "stderr": result.stderr, "code": result.code}
        if return_type == "none":
            return None
        raise WorkflowError(f"task '{name}' has unsupported run.return value {return_type!r}")

    def _execute_emit(
        self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str
    ) -> dict[str, Any]:
        """Render and publish one CloudEvent envelope."""
        port = self._environment.event_port
        if port is None:
            raise WorkflowError(f"task '{name}' uses emit but no workflow event port is configured")
        config = task.get("emit", {})
        event_config = config.get("event", {}) if isinstance(config, dict) else {}
        event = self._render_task_definition(event_config.get("with", {}), scope)
        if not isinstance(event, dict):
            raise WorkflowError(f"task '{name}' emit.event.with must evaluate to an object")
        if not isinstance(event.get("source"), str) or not event["source"]:
            raise WorkflowError(f"task '{name}' emit event requires a non-empty source")
        if not isinstance(event.get("type"), str) or not event["type"]:
            raise WorkflowError(f"task '{name}' emit event requires a non-empty type")
        envelope = copy.deepcopy(event)
        envelope.setdefault("specversion", "1.0")
        envelope.setdefault("id", str(uuid.uuid5(uuid.NAMESPACE_URL, scope["runId"] + ":" + path)))

        progress_map = scope.setdefault("eventProgress", {})
        progress = progress_map.get(path)
        if progress is not None:
            if (
                not isinstance(progress, dict)
                or progress.get("idempotencyKey") != f"{scope['runId']}:{path}"
                or progress.get("status") not in {"dispatching", "completed"}
                or not isinstance(progress.get("event"), dict)
            ):
                raise WorkflowError(f"task '{name}' restored emit progress is invalid")
            envelope = copy.deepcopy(progress["event"])
            if progress["status"] == "completed":
                return envelope
        else:
            progress = {
                "idempotencyKey": f"{scope['runId']}:{path}",
                "status": "dispatching",
                "event": copy.deepcopy(envelope),
            }
            progress_map[path] = progress
            self._on_checkpoint(path, self._snapshot_scope(scope))

        # A restored dispatching record republishes the same CloudEvent ID. The
        # host event adapter must deduplicate that ID to make uncertain publishes safe.
        port.publish(envelope)
        progress["status"] = "completed"
        self._on_checkpoint(path, self._snapshot_scope(scope))
        return envelope

    def _execute_listen(self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str) -> list[Any]:
        """Consume matching CloudEvents and checkpoint each durable delivery."""
        port = self._environment.event_port
        if port is None:
            raise WorkflowError(f"task '{name}' uses listen but no workflow event port is configured")
        config = task.get("listen", {})
        if not isinstance(config, dict):
            raise WorkflowError(f"task '{name}' listen configuration must be an object")
        strategy = config.get("to")
        if not isinstance(strategy, dict):
            raise WorkflowError(f"task '{name}' listen.to must be an event consumption strategy")
        modes = [mode for mode in ("one", "any", "all") if mode in strategy]
        if len(modes) != 1:
            raise WorkflowError(f"task '{name}' listen.to must define exactly one strategy")
        mode = modes[0]
        filters = strategy[mode]
        if mode == "one":
            filters = [filters]
        if not isinstance(filters, list) or not filters:
            raise WorkflowError(f"task '{name}' listen strategy must contain at least one event filter")
        deadline = scope.get("_deadline")
        progress_map = scope.setdefault("eventProgress", {})
        progress = progress_map.setdefault(
            path, {"events": [], "matchedFilters": [], "correlation": {}, "deliveryIds": []}
        )
        if not isinstance(progress, dict):
            raise WorkflowError(f"task '{name}' restored listen progress is invalid")
        consumed_raw = progress.get("events", [])
        matched_raw = progress.get("matchedFilters", [])
        delivery_ids_raw = progress.get("deliveryIds", [])
        correlation_raw = progress.get("correlation", {})
        if (
            not isinstance(consumed_raw, list)
            or not isinstance(matched_raw, list)
            or any(
                isinstance(index, bool) or not isinstance(index, int) or index < 0 for index in matched_raw
            )
            or not isinstance(delivery_ids_raw, list)
            or any(not isinstance(delivery_id, str) or not delivery_id for delivery_id in delivery_ids_raw)
            or len(delivery_ids_raw) != len(set(delivery_ids_raw))
            or not isinstance(correlation_raw, dict)
        ):
            raise WorkflowError(f"task '{name}' restored listen progress has invalid delivery state")
        if any(index >= len(filters) for index in matched_raw):
            raise WorkflowError(f"task '{name}' restored listen progress references an unknown filter")
        complete_raw = progress.get("complete", False)
        if not isinstance(complete_raw, bool):
            raise WorkflowError(f"task '{name}' restored listen completion flag must be a boolean")
        consumed: list[Any] = copy.deepcopy(consumed_raw)
        matched: set[int] = set(matched_raw)
        correlation: dict[str, Any] = correlation_raw
        acknowledged_ids: list[str] = list(delivery_ids_raw)
        acknowledged_set = set(acknowledged_ids)
        until = strategy.get("until") if mode == "any" else None
        already_complete = complete_raw or (
            (mode == "one" and bool(matched))
            or (mode == "all" and len(matched) == len(filters))
            or (mode == "any" and until is None and bool(matched))
        )
        subscription_id = f"{scope['runId']}:{path}"
        subscription = port.subscribe(subscription_id) if not already_complete else None
        try:
            while not already_complete:
                if self._environment.cancel_token.is_cancelled:
                    raise WorkflowCancelledError("workflow run was cancelled while listening for an event")
                receive_timeout = 0.1
                if deadline is not None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise WorkflowTimeoutError(f"task '{name}' timed out while listening for an event")
                    receive_timeout = min(receive_timeout, remaining)
                delivery = subscription.receive(timeout_seconds=receive_timeout)
                if delivery is None:
                    continue
                try:
                    event = delivery.event
                    delivery_id = delivery.delivery_id
                    if not delivery_id:
                        raise WorkflowError(f"task '{name}' received a delivery without a stable ID")
                    if delivery_id in acknowledged_set:
                        # A committed delivery can be redelivered if the broker did not
                        # observe the ack before a crash. Its checkpointed ID makes replay safe.
                        delivery.acknowledge()
                        continue
                    event_scope = dict(scope)
                    event_scope["event"] = event
                    event_scope["data"] = event.get("data")
                    if isinstance(until, str) and self._condition(until, event_scope):
                        progress["complete"] = True
                        acknowledged_ids.append(delivery_id)
                        self._checkpoint_event_progress(
                            path, progress, scope, len(consumed), delivery_id=delivery_id
                        )
                        acknowledged_set.add(delivery_id)
                        delivery.acknowledge()
                        already_complete = True
                        break
                    if isinstance(until, dict) and self._event_matches_strategy(
                        until, event, event_scope, correlation
                    ):
                        progress["complete"] = True
                        acknowledged_ids.append(delivery_id)
                        self._checkpoint_event_progress(
                            path, progress, scope, len(consumed), delivery_id=delivery_id
                        )
                        acknowledged_set.add(delivery_id)
                        delivery.acknowledge()
                        already_complete = True
                        break

                    candidate_indices = (
                        range(len(filters))
                        if mode != "all"
                        else (index for index in range(len(filters)) if index not in matched)
                    )
                    matched_index = next(
                        (
                            index
                            for index in candidate_indices
                            if self._event_matches_filter(filters[index], event, event_scope, correlation)
                        ),
                        None,
                    )
                    if matched_index is None:
                        # This listener did not consume the event. Release it for redelivery
                        # rather than advancing the subscription's durable offset.
                        delivery.reject()
                        continue

                    matched.add(matched_index)
                    read_mode = config.get("read", "data")
                    if read_mode == "envelope":
                        value = copy.deepcopy(event)
                    elif read_mode == "raw":
                        value = copy.deepcopy(event.get("raw", event))
                    else:
                        value = copy.deepcopy(event.get("data"))
                    consumed.append(value)
                    progress["events"] = copy.deepcopy(consumed)
                    progress["matchedFilters"] = sorted(matched)
                    progress["correlation"] = copy.deepcopy(correlation)
                    acknowledged_ids.append(delivery_id)
                    self._checkpoint_event_progress(
                        path, progress, scope, len(consumed), delivery_id=delivery_id
                    )
                    acknowledged_set.add(delivery_id)
                    delivery.acknowledge()

                    if mode in {"one", "all"} and (mode == "one" or len(matched) == len(filters)):
                        already_complete = True
                        break
                    if mode == "any" and until is None:
                        already_complete = True
                        break
                except Exception:
                    delivery.reject()
                    raise
        finally:
            if subscription is not None:
                subscription.close()
        foreach = config.get("foreach")
        if foreach is None:
            return consumed
        if not isinstance(foreach, dict) or not isinstance(foreach.get("do"), list):
            raise WorkflowError(f"task '{name}' listen.foreach must define a nested task list")
        item_name = str(foreach.get("item", "item"))
        index_name = str(foreach.get("at", "index"))
        transformed: list[Any] = []
        for index, event_value in enumerate(consumed):
            iterator_scope = copy.deepcopy(scope)
            iterator_scope[item_name] = copy.deepcopy(event_value)
            iterator_scope[index_name] = index
            iterator_scope["_expressionVariables"] = tuple(
                dict.fromkeys((*iterator_scope.get("_expressionVariables", ()), item_name, index_name))
            )
            iterator_scope["input"] = copy.deepcopy(event_value)
            iterator_scope["task"]["input"] = copy.deepcopy(event_value)
            self.execute(foreach["do"], iterator_scope, f"{path}/foreach/{index}")
            value = copy.deepcopy(iterator_scope.get("task", {}).get("output"))
            output_config = foreach.get("output") or {}
            if isinstance(output_config, dict) and "as" in output_config:
                value = self._renderer.render(output_config["as"], iterator_scope)
            if isinstance(output_config, dict) and isinstance(output_config.get("schema"), dict):
                self._validate_schema(value, output_config["schema"], f"task '{name}' listen.foreach output")
            export_config = foreach.get("export") or {}
            if isinstance(export_config, dict) and "as" in export_config:
                exported = self._renderer.render(export_config["as"], iterator_scope)
                if not isinstance(exported, dict):
                    raise WorkflowError(f"task '{name}' listen.foreach.export.as must evaluate to an object")
                if isinstance(export_config.get("schema"), dict):
                    self._validate_schema(
                        exported, export_config["schema"], f"task '{name}' listen.foreach export"
                    )
                scope["context"].clear()
                scope["context"].update(copy.deepcopy(exported))
            scope["steps"].update(
                {
                    key: copy.deepcopy(value)
                    for key, value in iterator_scope["steps"].items()
                    if key not in scope["steps"] or scope["steps"][key] != value
                }
            )
            scope["taskResults"].update(
                {
                    key: copy.deepcopy(value)
                    for key, value in iterator_scope["taskResults"].items()
                    if key not in scope["taskResults"]
                }
            )
            scope["taskTransitions"].update(iterator_scope["taskTransitions"])
            transformed.append(value)
        return transformed

    def _checkpoint_event_progress(
        self,
        path: str,
        progress: dict[str, Any],
        scope: dict[str, Any],
        sequence: int,
        *,
        delivery_id: str,
    ) -> None:
        """Persist the event and stable broker ID before acknowledging delivery."""
        delivery_ids = progress.setdefault("deliveryIds", [])
        if delivery_id not in delivery_ids:
            delivery_ids.append(delivery_id)
        scope.setdefault("eventProgress", {})[path] = copy.deepcopy(progress)
        self._on_checkpoint(f"{path}/event/{sequence}", self._snapshot_scope(scope))

    def _event_matches_strategy(
        self,
        strategy: dict[str, Any],
        event: dict[str, Any],
        event_scope: dict[str, Any],
        correlation: dict[str, Any],
    ) -> bool:
        modes = [mode for mode in ("one", "any", "all") if mode in strategy]
        if len(modes) != 1:
            return False
        mode = modes[0]
        filters = strategy[mode]
        if mode == "one":
            filters = [filters]
        return any(self._event_matches_filter(item, event, event_scope, correlation) for item in filters)

    def _event_matches_filter(
        self,
        event_filter: dict[str, Any],
        event: dict[str, Any],
        event_scope: dict[str, Any],
        correlation: dict[str, Any],
    ) -> bool:
        expected_attributes = event_filter.get("with", {})
        if not isinstance(expected_attributes, dict):
            return False
        for attribute, expected in expected_attributes.items():
            actual = event.get(attribute)
            if attribute == "data" and isinstance(expected, str):
                if not self._condition(expected, event_scope):
                    return False
                continue
            rendered = self._render_task_definition(expected, event_scope)
            if actual != rendered:
                return False
        for key, mapping in event_filter.get("correlate", {}).items():
            if not isinstance(mapping, dict) or "from" not in mapping:
                return False
            actual = self._render_task_definition(mapping["from"], event_scope)
            if "expect" in mapping:
                expected = self._render_task_definition(mapping["expect"], event_scope)
                if actual != expected:
                    return False
            elif key in correlation:
                if actual != correlation[key]:
                    return False
            else:
                correlation[key] = copy.deepcopy(actual)
        return True

    def _execute_fork(self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str) -> Any:
        """Execute isolated fork branches with durable, branch-local checkpoints."""
        config = task.get("fork")
        if not isinstance(config, dict):
            raise WorkflowError(f"task '{name}' fork configuration must be an object")
        branches = config.get("branches")
        if not isinstance(branches, list) or not branches:
            raise WorkflowError(f"task '{name}' fork.branches must be a non-empty task list")
        branch_names: list[str] = []
        for branch in branches:
            if not isinstance(branch, dict) or len(branch) != 1:
                raise WorkflowError(f"task '{name}' fork branches must be named task objects")
            branch_names.append(str(next(iter(branch))))
        if len(branch_names) != len(set(branch_names)):
            raise WorkflowError(f"task '{name}' fork contains duplicate branch names")
        compete = config.get("compete", False)
        if not isinstance(compete, bool):
            raise WorkflowError(f"task '{name}' fork.compete must be a boolean")

        base_steps = copy.deepcopy(scope["steps"])
        base_results = copy.deepcopy(scope["taskResults"])
        base_transitions = copy.deepcopy(scope["taskTransitions"])
        branch_tokens = [CancelToken(parent=self._environment.cancel_token) for _ in branches]
        checkpoint_lock = threading.RLock()
        fork_progress = scope.setdefault("forkProgress", {})
        saved_fork = fork_progress.get(path, {})
        if not isinstance(saved_fork, dict):
            raise WorkflowError(f"fork task '{name}' has invalid persisted branch progress")
        saved_winner = saved_fork.get("winner")
        if saved_winner is not None and (
            isinstance(saved_winner, bool)
            or not isinstance(saved_winner, int)
            or saved_winner < 0
            or saved_winner >= len(branches)
        ):
            raise WorkflowError(f"fork task '{name}' has an invalid persisted winner index")
        if saved_winner is not None:
            if not compete:
                raise WorkflowError(f"fork task '{name}' has a winner checkpoint but compete is disabled")
            winner_state = saved_fork.get(str(saved_winner))
            winner_path = f"{path}/fork/{saved_winner}"
            winner_status = winner_state.get("status") if isinstance(winner_state, dict) else None
            winner_paths = (
                winner_state.get("completedTaskPaths", []) if isinstance(winner_state, dict) else []
            )
            if not isinstance(winner_paths, list) or not all(isinstance(item, str) for item in winner_paths):
                raise WorkflowError(f"fork task '{name}' persisted winner has invalid completed paths")
            resumable_cancel = winner_status == "cancelled" and winner_path in winner_paths
            if winner_status not in {"running", "completed"} and not resumable_cancel:
                raise WorkflowError(f"fork task '{name}' persisted winner branch is not resumable")

        def run_branch(index: int) -> tuple[dict[str, Any], set[str]]:
            branch_name = branch_names[index]
            branch_path = f"{path}/fork/{index}"
            saved_branch = saved_fork.get(str(index), {})
            if not isinstance(saved_branch, dict):
                raise WorkflowError(f"fork task '{name}' branch '{branch_name}' has invalid progress")
            saved_status = saved_branch.get("status", "running")
            if saved_status not in {"running", "completed", "failed", "cancelled"}:
                raise WorkflowError(f"fork task '{name}' branch '{branch_name}' has invalid status")
            if saved_status == "failed":
                saved_error = saved_branch.get("error")
                if not isinstance(saved_error, dict):
                    raise WorkflowError(f"fork task '{name}' branch '{branch_name}' has no persisted failure")
                raise self._restore_problem_details(
                    saved_error, f"fork task '{name}' branch '{branch_name}' persisted error"
                )
            branch_scope = copy.deepcopy(scope)
            branch_scope.setdefault("forkProgress", {}).pop(path, None)
            saved_scope = saved_branch.get("scope")
            if saved_scope is not None:
                if not isinstance(saved_scope, dict):
                    raise WorkflowError(f"fork task '{name}' branch '{branch_name}' has invalid scope")
                branch_scope.update(copy.deepcopy(saved_scope))
            branch_scope["forkProgress"] = copy.deepcopy(branch_scope.get("forkProgress", {}))
            branch_scope["forkProgress"].pop(path, None)
            branch_scope["task"] = {
                "name": branch_name,
                "reference": branch_path,
                "output": branch_scope.get("task", {}).get("output"),
            }
            restored_paths = saved_branch.get("completedTaskPaths", [])
            if not isinstance(restored_paths, list) or not all(
                isinstance(item, str) for item in restored_paths
            ):
                raise WorkflowError(f"fork task '{name}' branch '{branch_name}' has invalid completed paths")

            executor_holder: dict[str, WorkflowTaskExecutor] = {}

            def checkpoint_branch(child_path: str, snapshot: dict[str, Any]) -> None:
                branch_snapshot = copy.deepcopy(snapshot)
                task_state = branch_snapshot.get("task")
                if isinstance(task_state, dict) and "output" in task_state:
                    branch_snapshot["input"] = copy.deepcopy(task_state["output"])
                with checkpoint_lock:
                    completed = executor_holder["executor"].completed_paths
                    fork_progress.setdefault(path, {})[str(index)] = {
                        "scope": branch_snapshot,
                        "completedTaskPaths": sorted(completed),
                        "status": "running",
                    }
                    if compete and branch_path in completed and fork_progress[path].get("winner") is None:
                        fork_progress[path]["winner"] = index
                        for other_index, token in enumerate(branch_tokens):
                            if other_index != index:
                                token.cancel()
                    self._on_checkpoint(child_path, self._snapshot_scope(scope))

            branch_executor = WorkflowTaskExecutor(
                handlers=self._handlers,
                renderer=self._renderer,
                parser=self._parser,
                environment=StepEnvironment(
                    emitter=self._environment.emitter,
                    budget=self._environment.budget,
                    cancel_token=branch_tokens[index],
                    event_port=self._environment.event_port,
                    run_port=self._environment.run_port,
                ),
                on_checkpoint=checkpoint_branch,
                on_step_started=self._on_step_started,
                on_step_completed=self._on_step_completed,
                completed_paths=set(restored_paths),
            )
            executor_holder["executor"] = branch_executor
            try:
                branch_executor.execute([branches[index]], branch_scope, branch_path, single_task_path=True)
            except Exception as error:
                with checkpoint_lock:
                    branch_state = {
                        "scope": self._snapshot_scope(branch_scope),
                        "completedTaskPaths": sorted(branch_executor.completed_paths),
                        "status": ("cancelled" if isinstance(error, WorkflowCancelledError) else "failed"),
                        "error": error.to_problem_details()
                        if isinstance(error, WorkflowError)
                        else {"detail": str(error)},
                    }
                    fork_progress.setdefault(path, {})[str(index)] = branch_state
                    self._on_checkpoint(branch_path, self._snapshot_scope(scope))
                raise
            with checkpoint_lock:
                fork_progress.setdefault(path, {})[str(index)] = {
                    "scope": self._snapshot_scope(branch_scope),
                    "completedTaskPaths": sorted(branch_executor.completed_paths),
                    "status": "completed",
                }
                if compete and fork_progress[path].get("winner") is None:
                    fork_progress[path]["winner"] = index
                    for other_index, token in enumerate(branch_tokens):
                        if other_index != index:
                            token.cancel()
                self._on_checkpoint(branch_path, self._snapshot_scope(scope))
            return branch_scope, branch_executor.completed_paths

        branch_indices = (
            [saved_winner] if compete and saved_winner is not None else list(range(len(branches)))
        )
        results_by_index: dict[int, tuple[dict[str, Any], set[str]]] = {}
        with ThreadPoolExecutor(
            max_workers=len(branch_indices), thread_name_prefix="brave-workflow-fork"
        ) as pool:
            futures: dict[Future[tuple[dict[str, Any], set[str]]], int] = {
                pool.submit(run_branch, index): index for index in branch_indices
            }
            if compete:
                pending = set(futures)
                failures: list[Exception] = []
                winner_result: tuple[dict[str, Any], set[str]] | None = None
                while pending and winner_result is None:
                    _completed, pending = wait(pending, return_when=FIRST_COMPLETED)
                    winner_index = fork_progress.get(path, {}).get("winner")
                    if winner_index is not None:
                        winner_future = next(
                            future for future, index in futures.items() if index == winner_index
                        )
                        try:
                            winner_result = winner_future.result()
                        except Exception as error:
                            failures.append(error)
                        break
                    for future in _completed:
                        try:
                            results_by_index[futures[future]] = future.result()
                        except Exception as error:
                            failures.append(error)
                if winner_result is None:
                    timeout_error = next(
                        (error for error in failures if isinstance(error, WorkflowTimeoutError)),
                        None,
                    )
                    if timeout_error is not None:
                        raise timeout_error
                    root_failures = [
                        error for error in failures if not isinstance(error, WorkflowCancelledError)
                    ]
                    if not root_failures:
                        raise next(error for error in failures if isinstance(error, WorkflowCancelledError))
                    if len(root_failures) == 1 and isinstance(root_failures[0], WorkflowError):
                        raise root_failures[0]
                    message = "; ".join(str(error) for error in root_failures)
                    raise WorkflowError(f"all branches of fork task '{name}' failed: {message}")
                winner_index = fork_progress[path]["winner"]
                for future, index in futures.items():
                    if index != winner_index:
                        branch_tokens[index].cancel()
                        future.cancel()
                if pending:
                    wait(pending)
                results_by_index[winner_index] = winner_result
            else:
                failures: list[Exception] = []
                pending = set(futures)
                while pending:
                    completed, pending = wait(pending, return_when=FIRST_EXCEPTION)
                    for future in completed:
                        index = futures[future]
                        try:
                            results_by_index[index] = future.result()
                        except Exception as error:
                            failures.append(error)
                    if failures:
                        for token in branch_tokens:
                            token.cancel()
                        for future in pending:
                            future.cancel()
                        if pending:
                            wait(pending)
                            for future in pending:
                                if future.cancelled():
                                    continue
                                try:
                                    results_by_index[futures[future]] = future.result()
                                except Exception as error:
                                    failures.append(error)
                        break
                if failures:
                    timeout_error = next(
                        (error for error in failures if isinstance(error, WorkflowTimeoutError)),
                        None,
                    )
                    if timeout_error is not None:
                        raise timeout_error
                    root_failures = [
                        error for error in failures if not isinstance(error, WorkflowCancelledError)
                    ]
                    if not root_failures:
                        raise next(error for error in failures if isinstance(error, WorkflowCancelledError))
                    if len(root_failures) == 1 and isinstance(root_failures[0], WorkflowError):
                        raise root_failures[0]
                    message = "; ".join(str(error) for error in root_failures)
                    raise WorkflowError(f"fork task '{name}' failed: {message}")

        results = [results_by_index[index] for index in sorted(results_by_index)]
        merged_steps: dict[str, Any] = {}
        merged_results: dict[str, Any] = {}
        merged_transitions: dict[str, Any] = {}
        completed_paths: set[str] = set()
        outputs: list[Any] = []
        for branch_scope, branch_paths in results:
            outputs.append(copy.deepcopy(branch_scope.get("task", {}).get("output")))
            for key, value in branch_scope["steps"].items():
                if key in base_steps and base_steps[key] == value:
                    continue
                if key in merged_steps and merged_steps[key] != value:
                    raise WorkflowError(
                        f"fork task '{name}' branches produced conflicting step output '{key}'"
                    )
                merged_steps[key] = copy.deepcopy(value)
            for key, value in branch_scope["taskResults"].items():
                if key not in base_results:
                    merged_results[key] = copy.deepcopy(value)
            for key, value in branch_scope["taskTransitions"].items():
                if key not in base_transitions:
                    merged_transitions[key] = copy.deepcopy(value)
            completed_paths.update(branch_paths - self._completed_paths)

        scope["steps"].update(merged_steps)
        scope["taskResults"].update(merged_results)
        scope["taskTransitions"].update(merged_transitions)
        self._completed_paths.update(completed_paths)
        fork_progress.pop(path, None)
        if completed_paths:
            snapshot = self._snapshot_scope(scope)
            for completed_path in sorted(completed_paths):
                self._on_checkpoint(completed_path, snapshot)
        return outputs[0] if compete else outputs

    def _apply_output_and_export(
        self, name: str, task: dict[str, Any], output: Any, scope: dict[str, Any]
    ) -> None:
        scope["task"]["output"] = copy.deepcopy(output)
        task_kind = self._task_kind(task)
        exposes_step = task_kind in {"call", "emit", "listen", "raise", "run", "wait"}
        if exposes_step:
            scope["steps"][name] = copy.deepcopy(output)
        output_config = task.get("output") or {}
        if isinstance(output_config, dict) and "as" in output_config:
            expression = output_config["as"]
            alias = self._step_alias(expression)
            if alias is not None:
                scope["steps"][alias] = copy.deepcopy(output)
            else:
                output = self._renderer.render(
                    expression,
                    scope,
                    root=output,
                    available_variables=(
                        "context",
                        "input",
                        "secrets",
                        "task",
                        "workflow",
                        "runtime",
                        "authorization",
                    ),
                )
                scope["task"]["output"] = copy.deepcopy(output)
                if exposes_step:
                    scope["steps"][name] = copy.deepcopy(output)
        export_config = task.get("export") or {}
        if isinstance(export_config, dict) and "as" in export_config:
            scope["output"] = copy.deepcopy(scope["task"]["output"])
            exported = self._renderer.render(
                export_config["as"],
                scope,
                root=scope["task"]["output"],
                available_variables=(
                    "context",
                    "input",
                    "output",
                    "secrets",
                    "task",
                    "workflow",
                    "runtime",
                    "authorization",
                ),
            )
            if not isinstance(exported, dict):
                raise WorkflowError(f"task '{name}' export.as must evaluate to an object")
            export_schema = export_config.get("schema")
            if isinstance(export_schema, dict):
                self._validate_schema(exported, export_schema, f"task '{name}' export")
            scope["context"].clear()
            scope["context"].update(copy.deepcopy(exported))

    def _complete(self, path: str, name: str, output: Any, scope: dict[str, Any]) -> None:
        scope["taskResults"][path] = copy.deepcopy(scope["task"].get("output", output))
        scope.setdefault("taskDeadlineAt", {}).pop(path, None)
        self._completed_paths.add(path)
        self._on_checkpoint(path, self._snapshot_scope(scope))
        if not scope.get("task", {}).get("composite", False):
            self._on_step_completed(name)

    def _consume_target_transitions(self, path: str, scope: dict[str, Any]) -> None:
        completed_sources = [source for source, target in scope["taskTransitions"].items() if target == path]
        if not completed_sources:
            return
        for source in completed_sources:
            del scope["taskTransitions"][source]
        self._on_checkpoint(path, self._snapshot_scope(scope))

    @staticmethod
    def _restore_problem_details(problem: Any, context: str) -> WorkflowError:
        """Recreate the concrete workflow error represented by a checkpoint."""
        if not isinstance(problem, dict):
            raise WorkflowError(f"{context} is invalid")
        error_type = problem.get("type")
        status = problem.get("status")
        title = problem.get("title")
        detail = problem.get("detail", "persisted workflow failure")
        instance = problem.get("instance")
        if (
            not isinstance(error_type, str)
            or not error_type.strip()
            or isinstance(status, bool)
            or not isinstance(status, int)
            or not 100 <= status <= 599
            or (title is not None and not isinstance(title, str))
            or not isinstance(detail, str)
            or (instance is not None and not isinstance(instance, str))
        ):
            raise WorkflowError(f"{context} has invalid Problem Details fields")
        error_class = WorkflowTimeoutError if error_type == WorkflowTimeoutError.error_type else WorkflowError
        return error_class(
            detail,
            error_type=error_type,
            status=status,
            title=title,
            detail=detail,
            instance=instance,
        )

    @staticmethod
    def _matches_error_filter(configuration: Any, error: WorkflowError) -> bool:
        """Match the static catch.errors.with properties against Problem Details."""
        if configuration is None:
            return True
        if not isinstance(configuration, dict):
            raise WorkflowError("try.catch.errors must be an object")
        error_filter = configuration.get("with")
        if error_filter is None:
            return True
        if not isinstance(error_filter, dict):
            raise WorkflowError("try.catch.errors.with must be an object")
        problem = error.to_problem_details()
        for key, expected in error_filter.items():
            actual_key = "detail" if key == "details" else key
            if problem.get(actual_key) != expected:
                return False
        return True

    @staticmethod
    def _resolve_retry_policy(configuration: Any, scope: dict[str, Any]) -> dict[str, Any] | None:
        """Resolve an inline or workflow-reusable retry policy."""
        if configuration is None:
            return None
        if isinstance(configuration, str):
            policies = scope.get("retries", {})
            if not isinstance(policies, dict) or configuration not in policies:
                raise WorkflowError(f"try.catch.retry references unknown retry policy '{configuration}'")
            configuration = policies[configuration]
        if not isinstance(configuration, dict):
            raise WorkflowError("try.catch.retry must resolve to a retry policy object")
        return configuration

    def _retry_allowed(
        self,
        policy: dict[str, Any],
        scope: dict[str, Any],
        error_name: str,
        retry_count: int,
        retry_started: float,
    ) -> bool:
        """Apply retry conditions and the configured count/duration limits."""
        when = policy.get("when")
        except_when = policy.get("exceptWhen")
        if when is not None and not self._condition(when, scope, (error_name,)):
            return False
        if except_when is not None and self._condition(except_when, scope, (error_name,)):
            return False
        limit = policy.get("limit", {})
        if not isinstance(limit, dict):
            raise WorkflowError("retry policy limit must be an object")
        attempt = limit.get("attempt", {})
        if not isinstance(attempt, dict):
            raise WorkflowError("retry policy limit.attempt must be an object")
        count = attempt.get("count")
        if count is not None:
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise WorkflowError("retry policy limit.attempt.count must be a non-negative integer")
            if retry_count >= count:
                return False
        duration = limit.get("duration")
        if duration is not None and time.time() - retry_started >= self._duration_seconds(duration):
            return False
        return True

    def _retry_delay(self, policy: dict[str, Any], retry_number: int) -> float:
        """Calculate the delay using the selected constant, linear, or exponential backoff."""
        base_delay = self._duration_seconds(policy.get("delay", {"seconds": 0}))
        backoff = policy.get("backoff") or {"constant": {}}
        if not isinstance(backoff, dict) or len(backoff) != 1:
            raise WorkflowError("retry policy backoff must select exactly one strategy")
        if isinstance(retry_number, bool) or not isinstance(retry_number, int) or retry_number < 1:
            raise WorkflowError("retry number must be a positive integer")
        if not math.isfinite(base_delay) or base_delay < 0:
            raise WorkflowError("retry policy delay must be a finite non-negative duration")
        try:
            if "linear" in backoff:
                delay = base_delay * retry_number
            elif "exponential" in backoff:
                delay = base_delay * (2 ** (retry_number - 1))
            elif "constant" in backoff:
                delay = base_delay
            else:
                raise WorkflowError("retry policy backoff must be constant, linear, or exponential")
        except OverflowError as error:
            raise WorkflowError("retry policy backoff exceeds the supported duration") from error
        if not math.isfinite(delay):
            raise WorkflowError("retry policy backoff exceeds the supported duration")
        jitter = policy.get("jitter")
        if jitter is not None:
            if not isinstance(jitter, dict) or "from" not in jitter or "to" not in jitter:
                raise WorkflowError("retry policy jitter must define from and to durations")
            jitter_from = self._duration_seconds(jitter["from"])
            jitter_to = self._duration_seconds(jitter["to"])
            if (
                not math.isfinite(jitter_from)
                or not math.isfinite(jitter_to)
                or jitter_from < 0
                or jitter_to < 0
            ):
                raise WorkflowError("retry policy jitter must be finite and non-negative")
            if jitter_from > jitter_to:
                raise WorkflowError("retry policy jitter.from must not exceed jitter.to")
            delay += random.uniform(jitter_from, jitter_to)
        if not math.isfinite(delay):
            raise WorkflowError("retry policy delay exceeds the supported duration")
        return delay

    def _retry_attempt_duration(self, policy: dict[str, Any]) -> float | None:
        limit = policy.get("limit", {})
        attempt = limit.get("attempt", {}) if isinstance(limit, dict) else {}
        if isinstance(attempt, dict) and attempt.get("duration") is not None:
            return self._duration_seconds(attempt["duration"])
        return None

    def _checkpoint_retry_progress(self, path: str, scope: dict[str, Any]) -> None:
        """Persist retry state without recording the enclosing try task as complete."""
        self._on_checkpoint(f"{path}/retry/state", self._snapshot_scope(scope))

    def _clear_retry_progress(self, path: str, scope: dict[str, Any]) -> None:
        progress = scope.setdefault("retryProgress", {})
        if path in progress:
            del progress[path]
            self._checkpoint_retry_progress(path, scope)

    def _wait_for_retry_until(self, deadline: float, name: str, scope: dict[str, Any]) -> None:
        """Wait until an absolute wall-clock deadline, preserving remaining delay on resume."""
        while True:
            if self._environment.cancel_token.is_cancelled:
                raise WorkflowCancelledError("workflow run was cancelled")
            self._check_deadline(name, scope)
            remaining = deadline - time.time()
            if remaining <= 0:
                return
            time.sleep(min(remaining, 0.1))

    def _condition(
        self, expression: Any, scope: dict[str, Any], additional_variables: tuple[str, ...] = ()
    ) -> bool:
        if expression is None:
            return True
        if not isinstance(expression, str):
            raise WorkflowError("runtime condition must be a string expression")
        if not expression.strip().startswith("${") or not expression.strip().endswith("}"):
            raise WorkflowError("runtime condition must use strict ${...} expression syntax")
        value = self._renderer.render(
            expression,
            scope,
            root=scope.get("input", scope.get("inputs")),
            available_variables=tuple(
                dict.fromkeys(
                    (
                        "context",
                        "input",
                        "secrets",
                        "task",
                        "workflow",
                        "runtime",
                        *scope.get("_expressionVariables", ()),
                        *additional_variables,
                    )
                )
            ),
        )
        return bool(value)

    def _render_task_definition(self, value: Any, scope: dict[str, Any]) -> Any:
        """Evaluate task-definition expressions using the task expression context."""
        return self._renderer.render(
            value,
            scope,
            root=scope.get("input", scope.get("inputs")),
            available_variables=(
                "context",
                "input",
                "secrets",
                "task",
                "workflow",
                "runtime",
                "authorization",
                *scope.get("_expressionVariables", ()),
            ),
        )

    @staticmethod
    def _validate_schema(value: Any, schema: dict[str, Any], label: str) -> None:
        """Validate workflow data against the complete JSON Schema 2020-12 dialect."""
        try:
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(schema, format_checker=FormatChecker())
            errors = sorted(
                validator.iter_errors(value),
                key=lambda error: (list(map(str, error.absolute_path)), error.message),
            )
        except Exception as error:
            raise WorkflowError(f"{label} schema is invalid: {error}") from error
        if errors:
            details = "; ".join(
                f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
                for error in errors[:10]
            )
            raise WorkflowError(f"{label} failed schema validation: {details}")

    def _task_deadline(
        self,
        name: str,
        task: dict[str, Any],
        parent_scope: dict[str, Any],
        path: str | None = None,
    ) -> float | None:
        """Resolve, persist, and restore an absolute task deadline across process restarts."""
        parent_deadline = parent_scope.get("_deadline")
        timeout = task.get("timeout")
        if path is None:
            # Workflow deadlines have their own checkpoint field and recovery path.
            if timeout is None:
                return parent_deadline
        else:
            deadlines = parent_scope.setdefault("taskDeadlineAt", {})
            if not isinstance(deadlines, dict):
                raise WorkflowError("restored task deadlines must be an object")
            if timeout is None:
                if path in deadlines:
                    raise WorkflowError(f"restored task '{name}' has a deadline but no timeout definition")
                return parent_deadline
        if isinstance(timeout, str):
            timeouts = parent_scope.get("timeouts", {})
            if not isinstance(timeouts, dict) or timeout not in timeouts:
                raise WorkflowError(
                    f"task '{name}' references unknown timeout '{timeout}'. "
                    "fix: define it under workflow use.timeouts"
                )
            timeout = timeouts[timeout]
        if not isinstance(timeout, dict) or "after" not in timeout:
            raise WorkflowError(
                f"task '{name}' timeout must define an after duration. "
                "fix: set timeout.after or reference a name under workflow use.timeouts"
            )
        if path is None:
            duration = self._duration_seconds(timeout["after"])
            if not math.isfinite(duration) or duration < 0:
                raise WorkflowError(f"task '{name}' timeout must be a finite non-negative duration")
            deadline = time.monotonic() + duration
        elif path in deadlines:
            persisted_deadline = deadlines[path]
            if (
                isinstance(persisted_deadline, bool)
                or not isinstance(persisted_deadline, (int, float))
                or not math.isfinite(persisted_deadline)
            ):
                raise WorkflowError(f"restored task '{name}' deadline is invalid")
            remaining = max(0.0, float(persisted_deadline) - time.time())
            deadline = time.monotonic() + remaining
        else:
            duration = self._duration_seconds(timeout["after"])
            if not math.isfinite(duration) or duration < 0:
                raise WorkflowError(f"task '{name}' timeout must be a finite non-negative duration")
            deadline = time.monotonic() + duration
            if path is not None:
                deadlines[path] = time.time() + duration
                self._on_checkpoint(f"{path}/timeout/deadline", self._snapshot_scope(parent_scope))
        return deadline if parent_deadline is None else min(deadline, parent_deadline)

    @staticmethod
    def _check_deadline(name: str, scope: dict[str, Any]) -> None:
        """Raise when the active task or any parent task has reached its deadline."""
        deadline = scope.get("_deadline")
        if deadline is not None and time.monotonic() >= deadline:
            raise WorkflowTimeoutError(f"task '{name}' exceeded its timeout")

    @staticmethod
    def _task_kind(task: dict[str, Any]) -> str:
        """Return the one task kind, excluding the nested do list of a for task."""
        task_kinds = (
            "call",
            "do",
            "emit",
            "for",
            "fork",
            "listen",
            "raise",
            "run",
            "set",
            "switch",
            "try",
            "wait",
        )
        kinds = [key for key in task_kinds if key in task and not (key == "do" and "for" in task)]
        if len(kinds) != 1:
            raise WorkflowError(f"task must define exactly one task kind; found {kinds!r}")
        return kinds[0]

    @staticmethod
    def _directive(task: dict[str, Any]) -> str | None:
        value = task.get("then")
        return None if value is None else str(value)

    @staticmethod
    def _task_scope(parent: dict[str, Any], name: str, path: str) -> dict[str, Any]:
        scope = dict(parent)
        scope["context"] = parent["context"]
        scope["inputs"] = parent["inputs"]
        scope["steps"] = parent["steps"]
        scope["task"] = {"name": name, "reference": path, "output": None}

        parent_pointer = parent.get("_taskPointer")
        parent_task = parent.get("task")
        parent_reference = parent_task.get("reference") if isinstance(parent_task, dict) else None
        path_parts = path.split("/")
        if isinstance(parent_pointer, str) and isinstance(parent_reference, str):
            reference_parts = parent_reference.split("/")
            if path_parts[: len(reference_parts)] != reference_parts:
                raise WorkflowError(f"task '{name}' has an inconsistent nested task path")
            pointer_parts = [*path_parts[len(reference_parts) :], name]
            pointer_prefix = parent_pointer
        else:
            pointer_parts = ["do", *path_parts, name]
            pointer_prefix = ""
        escaped_parts = [str(part).replace("~", "~0").replace("/", "~1") for part in pointer_parts]
        scope["_taskPointer"] = f"{pointer_prefix}/{'/'.join(escaped_parts)}"
        return scope

    @staticmethod
    def _snapshot_scope(scope: dict[str, Any]) -> dict[str, Any]:
        return {
            "inputs": copy.deepcopy(scope["inputs"]),
            "input": copy.deepcopy(scope.get("input", scope["inputs"])),
            "steps": copy.deepcopy(scope["steps"]),
            "context": copy.deepcopy(scope["context"]),
            "task": copy.deepcopy(scope.get("task", {})),
            "taskResults": copy.deepcopy(scope["taskResults"]),
            "taskTransitions": copy.deepcopy(scope["taskTransitions"]),
            "eventProgress": copy.deepcopy(scope.get("eventProgress", {})),
            "waitProgress": copy.deepcopy(scope.get("waitProgress", {})),
            "forkProgress": copy.deepcopy(scope.get("forkProgress", {})),
            "runProgress": copy.deepcopy(scope.get("runProgress", {})),
            "operationProgress": copy.deepcopy(scope.get("operationProgress", {})),
            "retryProgress": copy.deepcopy(scope.get("retryProgress", {})),
            "taskDeadlineAt": copy.deepcopy(scope.get("taskDeadlineAt", {})),
            "workflowDeadlineAt": copy.deepcopy(scope.get("workflowDeadlineAt")),
        }

    @staticmethod
    def _step_alias(expression: Any) -> str | None:
        if not isinstance(expression, str):
            return None
        match = re.fullmatch(r"\$\{\s*\.steps\.([A-Za-z0-9_-]+)\s*\}", expression)
        return match.group(1) if match else None

    @staticmethod
    def _add_calendar_months(value: datetime, months: int) -> datetime:
        """Add whole calendar months and clamp the day to the target month."""
        month_index = value.month - 1 + months
        year = value.year + month_index // 12
        month = month_index % 12 + 1
        day = min(value.day, calendar.monthrange(year, month)[1])
        return value.replace(year=year, month=month, day=day)

    @classmethod
    def _duration_seconds(cls, value: Any) -> float:
        """Convert an inline or ISO 8601 duration to seconds."""
        if isinstance(value, str):
            pattern = (
                r"^P(?=.)"
                r"(?:(?P<years>\d+(?:\.\d+)?)Y)?"
                r"(?:(?P<months>\d+(?:\.\d+)?)M)?"
                r"(?:(?P<weeks>\d+(?:\.\d+)?)W)?"
                r"(?:(?P<days>\d+(?:\.\d+)?)D)?"
                r"(?:T(?=\d)(?:(?P<hours>\d+(?:\.\d+)?)H)?"
                r"(?:(?P<minutes>\d+(?:\.\d+)?)M)?"
                r"(?:(?P<seconds>\d+(?:\.\d+)?)S)?)?$"
            )
            match = re.fullmatch(pattern, value)
            if match is None:
                raise WorkflowError(f"wait duration {value!r} must be a valid ISO 8601 duration")
            raw_parts = match.groupdict()
            specified_parts = [key for key, amount in raw_parts.items() if amount is not None]
            if "weeks" in specified_parts and len(specified_parts) > 1:
                raise WorkflowError("ISO 8601 week durations cannot be combined with other units")
            for key in specified_parts[:-1]:
                if "." in raw_parts[key]:
                    raise WorkflowError("only the smallest ISO 8601 duration unit may be fractional")
            parts = {key: float(amount) if amount is not None else 0.0 for key, amount in raw_parts.items()}
            if any(not math.isfinite(amount) or amount < 0 for amount in parts.values()):
                raise WorkflowError("wait duration components must be finite and non-negative")
            start = datetime.now(timezone.utc)
            target = start
            try:
                whole_years = int(parts["years"])
                target = cls._add_calendar_months(target, whole_years * 12)
                fractional_year = parts["years"] - whole_years
                if fractional_year:
                    next_year = cls._add_calendar_months(target, 12)
                    target += (next_year - target) * fractional_year

                whole_months = int(parts["months"])
                target = cls._add_calendar_months(target, whole_months)
                fractional_month = parts["months"] - whole_months
                if fractional_month:
                    next_month = cls._add_calendar_months(target, 1)
                    target += (next_month - target) * fractional_month
            except (OverflowError, ValueError) as error:
                raise WorkflowError("calendar duration exceeds the supported range") from error

            fixed_seconds = (
                parts["weeks"] * 604800
                + parts["days"] * 86400
                + parts["hours"] * 3600
                + parts["minutes"] * 60
                + parts["seconds"]
            )
            seconds = (target - start).total_seconds() + fixed_seconds
            if not math.isfinite(seconds):
                raise WorkflowError("wait duration exceeds the supported duration")
            return seconds

        if not isinstance(value, dict) or not value:
            raise WorkflowError("wait duration must be a non-empty object or ISO 8601 duration string")
        units = {
            "days": 86400,
            "hours": 3600,
            "minutes": 60,
            "seconds": 1,
            "milliseconds": 0.001,
        }
        unknown = set(value) - set(units)
        if unknown:
            raise WorkflowError(f"wait duration contains unsupported fields: {sorted(unknown)!r}")
        seconds = 0.0
        for unit, amount in value.items():
            if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
                raise WorkflowError(f"wait duration '{unit}' must be a non-negative integer")
            try:
                seconds += amount * units[unit]
            except OverflowError as error:
                raise WorkflowError("wait duration exceeds the supported duration") from error
            if not math.isfinite(seconds):
                raise WorkflowError("wait duration exceeds the supported duration")
        return seconds
