"""Structured Problem Details errors for Serverless Workflow execution."""

from __future__ import annotations

from typing import Any


class WorkflowError(RuntimeError):
    """Raised when a workflow definition or a step cannot proceed.

    The attributes follow the Serverless Workflow 1.0.0 Problem Details
    representation so try/catch filters can match stable error properties.
    """

    error_type = "https://open-workflow-specification.org/spec/1.0.0/errors/runtime"
    status_code = 500
    default_title = "Workflow Runtime Error"

    def __init__(
        self,
        message: str,
        *,
        error_type: str | None = None,
        status: int | None = None,
        title: str | None = None,
        detail: str | None = None,
        instance: str | None = None,
    ) -> None:
        super().__init__(message)
        self.type = error_type or self.error_type
        self.status = self.status_code if status is None else status
        self.title = title or self.default_title
        self.detail = detail or str(message)
        self.instance = instance

    def to_problem_details(self) -> dict[str, Any]:
        """Return the populated Problem Details fields for expression contexts."""
        result: dict[str, Any] = {
            "type": self.type,
            "status": self.status,
            "title": self.title,
            "detail": self.detail,
        }
        if self.instance is not None:
            result["instance"] = self.instance
        return result
