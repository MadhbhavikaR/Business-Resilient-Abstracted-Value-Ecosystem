"""Typed failure raised when a Serverless Workflow runtime expression is invalid."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowExpressionError(WorkflowError):
    """A runtime-expression failure with HTTP status 400."""

    status_code = 400
