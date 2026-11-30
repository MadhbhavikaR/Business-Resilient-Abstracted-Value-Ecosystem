"""One resolved action ready to run as a step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from brave_workflows.workflow.brave_workflows_operation_reference import OperationReference


@dataclass(frozen=True)
class StepCall:
    """Everything a step handler needs, with expressions already resolved.

    Attributes:
        step_name: Name under which the output is stored in the context.
        state_name: Serverless state that contains the action.
        operation: Parsed operation of the action.
        arguments: Resolved JSON arguments.
    """

    step_name: str
    state_name: str
    operation: OperationReference
    arguments: dict[str, Any]
