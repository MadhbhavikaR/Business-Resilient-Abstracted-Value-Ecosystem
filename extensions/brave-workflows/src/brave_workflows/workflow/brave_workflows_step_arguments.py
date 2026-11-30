"""Reads typed values from step arguments and reports bad types."""

from __future__ import annotations

from typing import Any

from brave_workflows.workflow.brave_workflows_step_call import StepCall
from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError


def required_text(call: StepCall, key: str) -> str:
    """Return a non-empty string argument or raise WorkflowStepError."""
    value = call.arguments.get(key)
    if not isinstance(value, str) or not value.strip():
        raise WorkflowStepError(f"step '{call.step_name}' requires a non-empty string '{key}'")
    return value


def optional_text(call: StepCall, key: str) -> str | None:
    """Return a string argument, or None when it is absent."""
    value = call.arguments.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise WorkflowStepError(f"step '{call.step_name}' argument '{key}' must be a string")
    return value


def optional_object(call: StepCall, key: str) -> dict[str, Any] | None:
    """Return an object argument, or None when it is absent."""
    value = call.arguments.get(key)
    if value is None:
        return None
    if not isinstance(value, dict):
        raise WorkflowStepError(f"step '{call.step_name}' argument '{key}' must be an object")
    return value


def optional_list(call: StepCall, key: str) -> list[Any] | None:
    """Return a list argument, or None when it is absent."""
    value = call.arguments.get(key)
    if value is None:
        return None
    if not isinstance(value, list):
        raise WorkflowStepError(f"step '{call.step_name}' argument '{key}' must be a list")
    return value


def optional_number(call: StepCall, key: str) -> float | None:
    """Return a numeric argument, or None when it is absent."""
    value = call.arguments.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise WorkflowStepError(f"step '{call.step_name}' argument '{key}' must be a number")
    return float(value)
