"""State read from a checkpoint, used to continue an interrupted run."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from brave_workflows.workflow.brave_workflows_run_position import RunPosition


@dataclass(frozen=True)
class ResumePoint:
    """Completed outputs and task-tree state required to continue a run."""

    steps: dict[str, Any]
    position: RunPosition
    completed_task_paths: frozenset[str] = field(default_factory=frozenset)
    workflow_context: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_checkpoint(cls, checkpoint: dict[str, Any]) -> ResumePoint:
        """Build a resume point from a stored checkpoint."""
        steps = checkpoint.get("steps")
        if not isinstance(steps, dict):
            raise ValueError("checkpoint has no steps object. fix: rerun the workflow")
        completed = checkpoint.get("completedTaskPaths", [])
        workflow_context = checkpoint.get("workflowContext", {})
        if not isinstance(completed, list) or not all(isinstance(path, str) for path in completed):
            raise ValueError("checkpoint completedTaskPaths must be an array of strings")
        if not isinstance(workflow_context, dict):
            raise ValueError("checkpoint workflowContext must be an object")
        return cls(
            steps=steps,
            position=RunPosition.from_dict(checkpoint.get("position")),
            completed_task_paths=frozenset(completed),
            workflow_context=workflow_context,
        )
