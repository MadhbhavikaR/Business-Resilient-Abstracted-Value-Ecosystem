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
        deadline_monotonic: Effective task deadline in the executor's monotonic clock,
            when the call is running under a task/workflow timeout.
        idempotency_key: Stable identity for this logical dispatch across run recovery.
            Host adapters should deduplicate this key when they support idempotency.
    """

    step_name: str
    state_name: str
    operation: OperationReference
    arguments: dict[str, Any]
    deadline_monotonic: float | None = None
    idempotency_key: str | None = None
