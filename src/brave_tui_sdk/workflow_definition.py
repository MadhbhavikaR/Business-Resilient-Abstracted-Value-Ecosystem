"""Workflow definition contract for TUI SDK consumers."""

from __future__ import annotations

from dataclasses import dataclass

from brave_tui_sdk.step_def import StepDef


@dataclass(frozen=True)
class WorkflowDefinition:
    """Declares a slash command to ordered step sequence mapping."""

    id: str
    command: str
    steps: tuple[StepDef, ...]
