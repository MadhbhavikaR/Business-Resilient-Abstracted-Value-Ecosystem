"""Where a run stands: the state to enter next and the action index inside it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RunPosition:
    """Position of the next action to run.

    Attributes:
        state_name: Name of the state to enter. None when no state is left.
        action_index: Index of the next action inside the state.
    """

    state_name: str | None
    action_index: int

    def to_dict(self) -> dict[str, Any]:
        """Return the JSON form stored in a checkpoint."""
        return {"stateName": self.state_name, "actionIndex": self.action_index}

    @classmethod
    def from_dict(cls, data: Any) -> RunPosition:
        """Parse the JSON form stored in a checkpoint.

        Raises:
            ValueError: If the value is missing or malformed.
        """
        if not isinstance(data, dict):
            raise ValueError(
                "checkpoint has no valid position. fix: rerun the workflow, because "
                "checkpoints written before resume support cannot be resumed"
            )
        state_name = data.get("stateName")
        action_index = data.get("actionIndex")
        if state_name is not None and not isinstance(state_name, str):
            raise ValueError("checkpoint position stateName must be a string or null")
        if not isinstance(action_index, int) or isinstance(action_index, bool):
            raise ValueError("checkpoint position actionIndex must be an integer")
        if action_index < 0:
            raise ValueError("checkpoint position actionIndex must not be negative")
        return cls(state_name=state_name, action_index=action_index)
