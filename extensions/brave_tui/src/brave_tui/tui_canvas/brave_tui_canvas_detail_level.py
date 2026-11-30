"""Discrete detail levels for node boxes."""

from __future__ import annotations

from enum import Enum


class CanvasDetailLevel(Enum):
    """Detail level. Higher levels draw more text per node."""

    OVERVIEW = "overview"
    COMPACT = "compact"
    NORMAL = "normal"
    DETAILED = "detailed"

    def step(self, delta: int) -> CanvasDetailLevel:
        """Return the level that is ``delta`` steps away, clamped to the range.

        Args:
            delta: Positive values zoom in (more detail). Negative values zoom out.

        """
        members = list(type(self))
        index = members.index(self) + delta
        return members[max(0, min(index, len(members) - 1))]
