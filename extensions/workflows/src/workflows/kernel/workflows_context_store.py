"""Run-scoped store for workflow inputs and step outputs."""

from __future__ import annotations

import copy
from typing import Any


class ContextStore:
    """Holds the inputs and the step outputs of one run.

    Reads return deep copies. A caller cannot change the store by mutating
    a returned value.

    Args:
        inputs: Caller-supplied workflow inputs.
    """

    def __init__(self, inputs: dict[str, Any] | None = None) -> None:
        self._inputs: dict[str, Any] = copy.deepcopy(dict(inputs or {}))
        self._steps: dict[str, Any] = {}

    def inputs_snapshot(self) -> dict[str, Any]:
        """Return a deep copy of the workflow inputs."""
        return copy.deepcopy(self._inputs)

    def steps_snapshot(self) -> dict[str, Any]:
        """Return a deep copy of all step outputs."""
        return copy.deepcopy(self._steps)

    def record_step(self, step_name: str, output: Any) -> None:
        """Store the output of a completed step.

        Args:
            step_name: Name of the step.
            output: JSON serializable output of the step.
        """
        self._steps[step_name] = copy.deepcopy(output)

    def snapshot(self) -> dict[str, Any]:
        """Return a deep copy of the full context with inputs and steps."""
        return {"inputs": self.inputs_snapshot(), "steps": self.steps_snapshot()}
