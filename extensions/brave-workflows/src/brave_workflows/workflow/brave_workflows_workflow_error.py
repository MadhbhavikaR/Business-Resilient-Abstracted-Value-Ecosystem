"""Base error for workflow definition and step failures."""

from __future__ import annotations


class WorkflowError(RuntimeError):
    """Raised when a workflow definition or a step cannot proceed."""
