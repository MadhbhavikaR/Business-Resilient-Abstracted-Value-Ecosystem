"""Builds StepCall objects from Serverless actions."""

from __future__ import annotations

import re
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_parser import OperationParser
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_template_renderer import TemplateRenderer
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError
from brave_workflows.workflow.brave_workflows_workflow_graph import WorkflowGraph

_RESULT_TARGET = re.compile(r"^\s*\$\{\s*\.steps\.([A-Za-z0-9_\-]+)\s*\}\s*$")


class StepCallBuilder:
    """Resolves one action of a state into a StepCall.

    Args:
        graph: Index of the workflow states and functions.
        renderer: Resolves expressions in arguments.
        parser: Parses operation URIs.
    """

    def __init__(self, graph: WorkflowGraph, renderer: TemplateRenderer, parser: OperationParser) -> None:
        self._graph = graph
        self._renderer = renderer
        self._parser = parser

    def build(self, state: Any, action: Any, scope: dict[str, Any]) -> StepCall:
        """Return the StepCall for one action.

        Args:
            state: The Serverless state that owns the action.
            action: The action object.
            scope: Expression scope with ``inputs`` and ``steps``.

        Raises:
            WorkflowError: If the action is malformed or an expression fails.
        """
        state_name = str(getattr(state, "name", "") or "")
        reference = getattr(action, "functionRef", None)
        if reference is None:
            raise WorkflowError(f"state '{state_name}' action has no functionRef")
        function = self._graph.function(str(getattr(reference, "refName", "") or ""))
        operation = self._parser.parse(str(getattr(function, "operation", "") or ""))
        arguments = self._renderer.render(dict(getattr(reference, "arguments", {}) or {}), scope)
        if not isinstance(arguments, dict):
            raise WorkflowError(f"state '{state_name}' function arguments must be an object")
        return StepCall(
            step_name=self._step_name(state_name, action),
            state_name=state_name,
            operation=operation,
            arguments=arguments,
        )

    @staticmethod
    def _step_name(state_name: str, action: Any) -> str:
        data_filter = getattr(action, "actionDataFilter", None)
        target = str(getattr(data_filter, "results", "") or "") if data_filter is not None else ""
        match = _RESULT_TARGET.match(target)
        return match.group(1) if match is not None else state_name
