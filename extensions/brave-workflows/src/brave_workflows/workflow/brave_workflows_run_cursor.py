"""Mutable holder of the current run position, shared by the runner's helpers."""

from __future__ import annotations

from brave_workflows.workflow.brave_workflows_run_position import RunPosition


class RunCursor:
    """Tracks the position of a run while it walks its states.

    Args:
        position: The position where the walk starts.
    """

    def __init__(self, position: RunPosition) -> None:
        self._position = position

    @property
    def position(self) -> RunPosition:
        """Return the current position."""
        return self._position

    def move_to(self, position: RunPosition) -> None:
        """Set the current position."""
        self._position = position
