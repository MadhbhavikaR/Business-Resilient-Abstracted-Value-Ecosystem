"""Typed failure raised when a Serverless Workflow runtime expression is invalid."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class WorkflowExpressionError(WorkflowError):
    """A runtime-expression failure with the standard expression error identity."""

    error_type = "https://open-workflow-specification.org/spec/1.0.0/errors/expression"
    status_code = 400
    default_title = "Workflow Expression Error"
