"""Signal that a task exceeded its configured time limit."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowTimeoutError(WorkflowError):
    """A timeout error using the Serverless Workflow standard type and status."""

    error_type = "https://open-workflow-specification.org/spec/1.0.0/errors/timeout"
    status_code = 408
    default_title = "Workflow Timeout"
