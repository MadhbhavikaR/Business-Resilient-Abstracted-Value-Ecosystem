"""Terminal result of one workflow run."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from brave_workflows.kernel.brave_workflows_run_status import RunStatus


@dataclass(frozen=True)
class WorkflowRunResult:
    """Outcome of a run. Holds the step outputs and the failure reason, if any.

    Attributes:
        run_id: Identifier of the run.
        workflow_id: Identifier of the workflow.
        status: Terminal run status.
        steps: Output of each completed step, by step name.
        error_message: Failure or cancellation reason. Empty on success.
        git_changes: Repository paths changed by the run. Empty when the Git layer is off.
        warnings: Non-fatal notes, such as a disabled Git layer or a failed Git finish.
    """

    run_id: str
    workflow_id: str
    status: RunStatus
    steps: dict[str, Any] = field(default_factory=dict)
    output: Any = None
    error_message: str = ""
    git_changes: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
