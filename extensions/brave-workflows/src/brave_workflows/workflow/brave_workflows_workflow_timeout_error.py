"""Signal that a step exceeded its time limit. The run ends as TIMED_OUT."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowTimeoutError(WorkflowError):
    """Raised when a harness call ends with the timed-out outcome."""
