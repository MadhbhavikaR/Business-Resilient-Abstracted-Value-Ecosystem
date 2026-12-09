"""Per-run services passed to every step handler."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from brave_workflows.kernel.brave_workflows_cancel_token import CancelToken
from brave_workflows.kernel.brave_workflows_execution_budget import ExecutionBudget
from brave_workflows.kernel.brave_workflows_run_event_emitter import RunEventEmitter
from brave_workflows.workflow.brave_workflows_event_port import WorkflowEventPort
from brave_workflows.workflow.brave_workflows_run_port import RunPort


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
    event_port: WorkflowEventPort | None = None
    run_port: RunPort | None = None
    authentications: Mapping[str, Any] = field(default_factory=dict)
    secrets: Mapping[str, Any] = field(default_factory=dict)
