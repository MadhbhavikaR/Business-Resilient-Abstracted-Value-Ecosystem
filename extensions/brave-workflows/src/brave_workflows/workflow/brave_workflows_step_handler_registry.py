"""Maps each operation kind to the strategy that executes it."""

from __future__ import annotations

from collections.abc import Iterable

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_handler import StepHandler
from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class StepHandlerRegistry:
    """Holds one handler per operation kind.

    Args:
        handlers: Handlers to register. Each kind must appear once.
    """

    def __init__(self, handlers: Iterable[StepHandler]) -> None:
        self._handlers: dict[OperationKind, StepHandler] = {}
        for handler in handlers:
            if handler.kind in self._handlers:
                raise WorkflowError(f"duplicate step handler for '{handler.kind.value}'")
            self._handlers[handler.kind] = handler

    def get(self, kind: OperationKind) -> StepHandler:
        """Return the handler for a kind.

        Raises:
            WorkflowError: If no handler serves the kind.
        """
        handler = self._handlers.get(kind)
        if handler is None:
            raise WorkflowError(f"no step handler registered for '{kind.value}'")
        return handler
