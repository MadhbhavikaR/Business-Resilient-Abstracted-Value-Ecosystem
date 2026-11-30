"""Raised when the Git transaction layer cannot read or record repository state."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_workflow_error import WorkflowError


class GitError(WorkflowError):
    """A git command failed while the layer tracked a run."""
