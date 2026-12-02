"""Recursive executor for Serverless Workflow 1.0 task trees.

This module owns task-tree traversal and task scopes. Call implementations stay
behind StepHandler ports. Completed task paths and the workflow context are
checkpointed after each task so a restarted run can skip completed work.
"""

from __future__ import annotations

import copy
import time
from collections.abc import Callable
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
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

    def execute(self, tasks: Any, scope: dict[str, Any], prefix: str = "") -> str:
        """Execute a named task list; return continue, exit, or end."""
        if not isinstance(tasks, list):
            raise WorkflowError("task list must be an array of named task objects")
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
            item = tasks[index]
            name, body = next(iter(item.items()))
            path = f"{prefix}/{index}" if prefix else str(index)
            if path in self._completed_paths:
                scope.setdefault("task", {})["output"] = copy.deepcopy(scope["taskResults"].get(path))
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
            input_config = body.get("input") or {}
            if isinstance(input_config, dict) and "from" in input_config:
                task_scope["input"] = self._renderer.render(input_config["from"], task_scope)
            else:
                task_scope["input"] = scope.get("input", scope["inputs"])
            task_scope["task"]["input"] = copy.deepcopy(task_scope["input"])
            if not self._condition(body.get("if"), task_scope):
                self._completed_paths.add(path)
                self._on_checkpoint(path, self._snapshot_scope(task_scope))
                self._consume_target_transitions(path, task_scope)
                index += 1
                continue

            task_kind = next(
                key
                for key in (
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
                if key in body
            )
            operation_label = (
                self._parser.parse(str(body["call"])).kind.value if task_kind == "call" else task_kind
            )
            self._on_step_started(name, operation_label)
            output, directive = self._execute_task(name, body, task_scope, path)
            self._apply_output_and_export(name, body, output, task_scope)
            self._complete(path, name, output, task_scope)
            self._consume_target_transitions(path, task_scope)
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
                if target_index <= index:
                    target_path = f"{prefix}/{target_index}" if prefix else str(target_index)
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

    def _execute_task(
        self, name: str, task: dict[str, Any], scope: dict[str, Any], path: str
    ) -> tuple[Any, str | None]:
        kinds = [
            key
            for key in (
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
            if key in task
        ]
        if len(kinds) != 1:
            raise WorkflowError(
                f"task '{name}' must define exactly one task kind; found {kinds!r}"
            )
        kind = kinds[0]
        directive: str | None = None

        if kind == "call":
            operation_name = task["call"]
            if not isinstance(operation_name, str):
                raise WorkflowError(f"task '{name}' call target must be a string")
            arguments = self._renderer.render(task.get("with", {}), scope)
            if not isinstance(arguments, dict):
                raise WorkflowError(f"task '{name}' with must evaluate to an object")
            operation = self._parser.parse(operation_name)
            call = StepCall(
                step_name=name,
                state_name=name,
                operation=operation,
                arguments=arguments,
            )
            output = self._handlers.get(operation.kind).handle(call, self._environment)
            return output, self._directive(task)

        if kind == "do":
            directive = self.execute(task["do"], scope, f"{path}/do")
            if directive == _EXIT:
                directive = _CONTINUE
            return scope.get("task", {}).get("output"), self._directive(task) or directive

        if kind == "set":
            values = self._renderer.render(task["set"], scope)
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

        if kind == "for":
            config = task["for"]
            values = self._renderer.render(config["in"], scope)
            if not isinstance(values, list):
                raise WorkflowError(f"task '{name}' for.in must evaluate to an array")
            each_name = str(config.get("each", "item"))
            index_name = str(config.get("at", "index"))
            results: list[Any] = []
            for loop_index, value in enumerate(values):
                loop_scope = self._task_scope(scope, name, f"{path}/i{loop_index}")
                loop_scope[each_name] = value
                loop_scope[index_name] = loop_index
                while_condition = task.get("while")
                if while_condition is not None and not self._condition(while_condition, loop_scope):
                    break
                iteration_prefix = f"{path}/i{loop_index}/do"
                loop_directive = self.execute(task["do"], loop_scope, iteration_prefix)
                results.append(
                    {
                        result_path: copy.deepcopy(result)
                        for result_path, result in scope["taskResults"].items()
                        if result_path.startswith(iteration_prefix + "/")
                    }
                )
                if loop_directive == _END:
                    return results, _END
                if loop_directive == _EXIT:
                    break
            return results, self._directive(task)

        if kind == "try":
            try:
                directive = self.execute(task["try"], scope, f"{path}/try")
            except (WorkflowCancelledError, WorkflowTimeoutError):
                raise
            except WorkflowError as error:
                catch = task.get("catch", {})
                error_name = str(catch.get("as", "error"))
                scope[error_name] = {"message": str(error)}
                catch_tasks = catch.get("do")
                if catch_tasks is None:
                    raise
                when = catch.get("when")
                except_when = catch.get("exceptWhen")
                if when is not None and not self._condition(when, scope):
                    raise
                if except_when is not None and self._condition(except_when, scope):
                    raise
                directive = self.execute(catch_tasks, scope, f"{path}/catch")
            if directive == _EXIT:
                directive = _CONTINUE
            return scope.get("task", {}).get("output"), self._directive(task) or directive

        if kind == "raise":
            error = task["raise"].get("error", {})
            if isinstance(error, str):
                message = error
            else:
                message = str(self._renderer.render(error, scope))
            raise WorkflowError(f"workflow task '{name}' raised: {message}")

        if kind == "wait":
            seconds = self._duration_seconds(task["wait"])
            deadline = time.monotonic() + seconds
            while True:
                if self._environment.cancel_token.is_cancelled:
                    raise WorkflowCancelledError("workflow run was cancelled")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(remaining, 0.1))
            return None, self._directive(task)

        # These tasks need external runtime ports and lifecycle contracts; do
        # not silently treat them as successful no-ops.
        raise WorkflowError(f"task '{name}' uses '{kind}', which requires a configured runtime adapter")

    def _apply_output_and_export(
        self, name: str, task: dict[str, Any], output: Any, scope: dict[str, Any]
    ) -> None:
        scope["task"]["output"] = copy.deepcopy(output)
        scope["steps"][name] = copy.deepcopy(output)
        output_config = task.get("output") or {}
        if isinstance(output_config, dict) and "as" in output_config:
            expression = output_config["as"]
            alias = self._step_alias(expression)
            if alias is not None:
                scope["steps"][alias] = copy.deepcopy(output)
            else:
                output = self._renderer.render(expression, scope)
                scope["task"]["output"] = copy.deepcopy(output)
                scope["steps"][name] = copy.deepcopy(output)
        export_config = task.get("export") or {}
        if isinstance(export_config, dict) and "as" in export_config:
            exported = self._renderer.render(export_config["as"], scope)
            if not isinstance(exported, dict):
                raise WorkflowError(f"task '{name}' export.as must evaluate to an object")
            scope["context"].update(copy.deepcopy(exported))

    def _complete(self, path: str, name: str, output: Any, scope: dict[str, Any]) -> None:
        scope["taskResults"][path] = copy.deepcopy(scope["task"].get("output", output))
        self._completed_paths.add(path)
        self._on_checkpoint(path, self._snapshot_scope(scope))
        self._on_step_completed(name)

    def _consume_target_transitions(self, path: str, scope: dict[str, Any]) -> None:
        completed_sources = [
            source
            for source, target in scope["taskTransitions"].items()
            if target == path
        ]
        if not completed_sources:
            return
        for source in completed_sources:
            del scope["taskTransitions"][source]
        self._on_checkpoint(path, self._snapshot_scope(scope))

    def _condition(self, expression: Any, scope: dict[str, Any]) -> bool:
        if expression is None:
            return True
        if not isinstance(expression, str):
            raise WorkflowError("runtime condition must be a string expression")
        template = expression if expression.strip().startswith("${") else f"${{ {expression} }}"
        value = self._renderer.render(template, scope)
        return bool(value)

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
        return scope

    @staticmethod
    def _snapshot_scope(scope: dict[str, Any]) -> dict[str, Any]:
        return {
            "inputs": copy.deepcopy(scope["inputs"]),
            "steps": copy.deepcopy(scope["steps"]),
            "context": copy.deepcopy(scope["context"]),
            "taskResults": copy.deepcopy(scope["taskResults"]),
            "taskTransitions": copy.deepcopy(scope["taskTransitions"]),
        }

    @staticmethod
    def _step_alias(expression: Any) -> str | None:
        if not isinstance(expression, str):
            return None
        import re

        match = re.fullmatch(r"\$\{\s*\.steps\.([A-Za-z0-9_-]+)\s*\}", expression)
        return match.group(1) if match else None

    @staticmethod
    def _duration_seconds(value: Any) -> float:
        if not isinstance(value, dict):
            raise WorkflowError("wait duration must be an object")
        units = {
            "days": 86400,
            "hours": 3600,
            "minutes": 60,
            "seconds": 1,
            "nanos": 1e-9,
        }
        seconds = 0.0
        for unit, multiplier in units.items():
            amount = value.get(unit, 0)
            if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0:
                raise WorkflowError(f"wait duration '{unit}' must be a non-negative number")
            seconds += amount * multiplier
        return seconds
