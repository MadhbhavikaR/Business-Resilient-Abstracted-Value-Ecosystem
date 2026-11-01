"""Workflow screen model types."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkflowScreenModel:
    workflow_id: str
    step_index: int

