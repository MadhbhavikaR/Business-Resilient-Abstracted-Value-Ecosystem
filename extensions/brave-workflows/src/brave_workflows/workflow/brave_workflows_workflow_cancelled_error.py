"""Signal that a caller cancelled the run. Not a failure of any step."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowCancelledError(WorkflowError):
    """Raised between steps or inside a harness call when cancellation is requested."""
