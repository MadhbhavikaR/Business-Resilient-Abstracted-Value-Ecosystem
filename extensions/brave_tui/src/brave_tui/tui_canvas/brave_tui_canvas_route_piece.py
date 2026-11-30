"""One vertical or bent step of an edge between two adjacent ranks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CanvasRoutePiece:
    """Step of one edge chain between ranks ``gap`` and ``gap + 1``.

    Attributes:
        edge_index: Index of the edge the piece belongs to.
        gap: Rank of the upper entry. The piece crosses the gap below it.
        upper: Layer entry above the gap. It is a node or a dummy id.
        lower: Layer entry below the gap.
        x_upper: Column of the upper entry centre.
        x_lower: Column of the lower entry centre.
        lane: Lane index inside the gap. It is -1 for straight pieces.

    """

    edge_index: int
    gap: int
    upper: str
    lower: str
    x_upper: int
    x_lower: int
    lane: int = -1

    @property
    def straight(self) -> bool:
        """Return True when the piece runs straight down without a lane."""
        return self.x_upper == self.x_lower

    @property
    def span(self) -> tuple[int, int]:
        """Return the lowest and highest column the lane must cover."""
        return min(self.x_upper, self.x_lower), max(self.x_upper, self.x_lower)
