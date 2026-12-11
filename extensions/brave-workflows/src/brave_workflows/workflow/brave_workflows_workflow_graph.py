"""Linear adapter for top-level Serverless Workflow 1.0 call tasks.

This adapter is transitional: composite task kinds are dispatched by the
recursive task engine as it is implemented. It does not narrow catalog
validation or require BRAVE-specific call targets.
"""

from __future__ import annotations

from dataclasses import fields, is_dataclass
from types import SimpleNamespace
from typing import Any

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


def _plain_data(value: Any) -> Any:
    """Convert SDK dataclasses into mappings while preserving YAML aliases."""
    if is_dataclass(value) and not isinstance(value, type):
        result: dict[str, Any] = {}
        for item in fields(value):
            field_value = getattr(value, item.name)
            if field_value is None:
                continue
            key = item.metadata.get("alias", item.name)
            result[key] = _plain_data(field_value)
        return result
    if isinstance(value, dict):
        return {key: _plain_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain_data(item) for item in value]
    return value


class WorkflowGraph:
    """Adapt top-level call tasks to the existing checkpoint cursor."""

    def __init__(self, definition: ServerlessWorkflowDefinition) -> None:
        self._workflow_id = definition.workflow_id
        items = list(getattr(definition.workflow, "do", []) or [])
        if not items:
            raise WorkflowError(f"workflow '{self._workflow_id}' has no tasks")

        names = [str(getattr(item, "name", "") or "").strip() for item in items]
        if any(not name for name in names):
            raise WorkflowError(f"workflow '{self._workflow_id}' contains an unnamed task")
        if len(names) != len(set(names)):
            raise WorkflowError(f"workflow '{self._workflow_id}' contains duplicate task names")

        self._start = names[0]
        self._states: dict[str, Any] = {}
        for index, item in enumerate(items):
            task = getattr(item, "task", None)
            operation = str(getattr(task, "call", "") or "").strip()
            if not operation:
                task_kind = type(task).__name__ if task is not None else "unknown"
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' uses task kind "
                    f"'{task_kind}' which is not yet executable"
                )
            arguments = _plain_data(getattr(task, "with_", None) or {})
            if not isinstance(arguments, dict):
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' with must be an object"
                )
            output = _plain_data(getattr(task, "output", None) or {})
            result_target = output.get("as", "") if isinstance(output, dict) else ""
            action = SimpleNamespace(
                functionRef=SimpleNamespace(refName=operation, arguments=arguments),
                actionDataFilter=SimpleNamespace(results=result_target),
            )
            then = str(getattr(task, "then", "") or "").strip()
            if then not in {"", "continue", "end"}:
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' has unsupported "
                    f"flow directive '{then}' in the current execution adapter"
                )
            next_name = names[index + 1] if index + 1 < len(names) and then != "end" else None
            state = SimpleNamespace(
                name=names[index],
                actions=[action],
                end=next_name is None,
                transition=next_name,
            )
            self._states[names[index]] = state

    @property
    def start_state(self) -> str:
        """Return the first task name."""
        return self._start

    def state(self, name: str) -> Any:
        """Return the task-backed state with the given name."""
        state = self._states.get(name)
        if state is None:
            raise WorkflowError(f"workflow '{self._workflow_id}' references unknown task '{name}'")
        return state

    @staticmethod
    def next_state(state: Any) -> str | None:
        """Return the next task, or None when the workflow ends."""
        if bool(getattr(state, "end", False)):
            return None
        target = str(getattr(state, "transition", "") or "").strip()
        return target or None
