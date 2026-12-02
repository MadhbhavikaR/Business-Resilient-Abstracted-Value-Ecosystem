"""Linear task graph for the BRAVE-supported Serverless Workflow 1.0 subset."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowGraph:
    """Adapts ordered Specification 1.0 tasks to the runner's checkpoint graph."""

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
            if not operation.startswith("brave://"):
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' uses "
                    f"unsupported call '{operation}'"
                )
            arguments = getattr(task, "with_", None) or {}
            if not isinstance(arguments, dict):
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' with must be an object"
                )
            output = getattr(task, "output", None)
            if isinstance(output, dict):
                result_target = output.get("as", "")
            else:
                result_target = getattr(output, "as_", "") if output is not None else ""
            action = SimpleNamespace(
                functionRef=SimpleNamespace(refName=operation, arguments=arguments),
                actionDataFilter=SimpleNamespace(results=result_target),
            )
            then = str(getattr(task, "then", "") or "").strip()
            if then not in {"", "continue", "end"}:
                raise WorkflowError(
                    f"workflow '{self._workflow_id}' task '{names[index]}' has unsupported "
                    f"then directive '{then}'"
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
