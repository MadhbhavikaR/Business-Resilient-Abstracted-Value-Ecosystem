"""Workflow definition model."""

from __future__ import annotations

from dataclasses import dataclass

from tui_workflows.step_def import StepDef


@dataclass(frozen=True)
class WorkflowDefinition:
    """Declares a slash command to ordered step sequence mapping."""

    id: str
    command: str
    steps: tuple[StepDef, ...]
