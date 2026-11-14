"""Error raised when one step fails with a known cause."""

from __future__ import annotations

from workflows.workflow.workflows_workflow_error import WorkflowError


class WorkflowStepError(WorkflowError):
    """Signals that a step failed, for example on validation or a harness error."""
