"""Per-run services passed to every step handler."""

from __future__ import annotations

from dataclasses import dataclass

from workflows.kernel.workflows_cancel_token import CancelToken
from workflows.kernel.workflows_execution_budget import ExecutionBudget
from workflows.kernel.workflows_run_event_emitter import RunEventEmitter


@dataclass(frozen=True)
class StepEnvironment:
    """Run-scoped services. Handlers never create these themselves.

    Attributes:
        emitter: Publishes events that belong to this run.
        budget: Counts transitions and AI attempts for this run.
        cancel_token: Set when the caller cancels the run.
    """

    emitter: RunEventEmitter
    budget: ExecutionBudget
    cancel_token: CancelToken
