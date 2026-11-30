"""State read from a checkpoint, used to continue an interrupted run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from brave_workflows.workflow.brave_workflows_run_position import RunPosition


@dataclass(frozen=True)
class ResumePoint:
    """Completed step outputs and the position where a run continues.

    Attributes:
        steps: Output of each completed step, by step name.
        position: The next action to run.
    """

    steps: dict[str, Any]
    position: RunPosition

    @classmethod
    def from_checkpoint(cls, checkpoint: dict[str, Any]) -> ResumePoint:
        """Build a resume point from a stored checkpoint.

        Raises:
            ValueError: If the checkpoint lacks steps or a valid position.
        """
        steps = checkpoint.get("steps")
        if not isinstance(steps, dict):
            raise ValueError("checkpoint has no steps object. fix: rerun the workflow")
        return cls(steps=steps, position=RunPosition.from_dict(checkpoint.get("position")))
