"""Strategy port for executing one operation kind."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_kind import OperationKind
from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_step_environment import StepEnvironment


class StepHandler(ABC):
    """Executes the calls of one operation kind and returns a JSON output."""

    @property
    @abstractmethod
    def kind(self) -> OperationKind:
        """Return the operation kind this handler serves."""

    @abstractmethod
    def handle(self, call: StepCall, env: StepEnvironment) -> dict[str, Any]:
        """Run one step.

        Args:
            call: The resolved step.
            env: Run-scoped services.

        Returns:
            JSON object stored under the step name in the context.

        Raises:
            WorkflowError: If the step fails.
        """
