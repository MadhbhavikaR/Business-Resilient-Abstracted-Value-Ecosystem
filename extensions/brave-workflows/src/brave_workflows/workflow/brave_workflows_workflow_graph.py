"""Index of the states and functions of one Serverless workflow."""

from __future__ import annotations

from typing import Any

from brave_core_sdk.serverless_workflow_definition import ServerlessWorkflowDefinition

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowGraph:
    """Looks up states, functions, and transitions by name.

    Args:
        definition: Validated Serverless workflow definition.
    """

    def __init__(self, definition: ServerlessWorkflowDefinition) -> None:
        self._workflow_id = definition.workflow_id
        workflow = definition.workflow
        self._start = str(getattr(workflow, "start", "") or "").strip()
        self._states = {
            str(state.name): state for state in list(getattr(workflow, "states", []) or []) if state.name
        }
        self._functions = {
            str(function.name): function
            for function in list(getattr(workflow, "functions", []) or [])
            if getattr(function, "name", None)
        }

    @property
    def start_state(self) -> str:
        """Return the name of the first state.

        Raises:
            WorkflowError: If the workflow has no start state.
        """
        if not self._start:
            raise WorkflowError(f"workflow '{self._workflow_id}' has no start state")
        return self._start

    def state(self, name: str) -> Any:
        """Return the state object with the given name.

        Raises:
            WorkflowError: If no such state exists.
        """
        state = self._states.get(name)
        if state is None:
            raise WorkflowError(f"workflow '{self._workflow_id}' references unknown state '{name}'")
        return state

    def function(self, name: str) -> Any:
        """Return the function object with the given name.

        Raises:
            WorkflowError: If no such function exists.
        """
        function = self._functions.get(name)
        if function is None:
            raise WorkflowError(f"workflow '{self._workflow_id}' references unknown function '{name}'")
        return function

    @staticmethod
    def next_state(state: Any) -> str | None:
        """Return the transition target of a state, or None when the state ends the run."""
        if bool(getattr(state, "end", False)):
            return None
        target = str(getattr(state, "transition", "") or "").strip()
        return target or None
