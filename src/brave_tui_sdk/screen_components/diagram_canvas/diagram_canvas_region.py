"""Selectable rectangle on a diagram canvas."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DiagramCanvasRegion:
    """Rectangle of cells that one selectable item occupies.

    Attributes:
        key: Identifier that the caller uses for the item.
        x: Left column.
        y: Top row.
        width: Number of columns. It is at least 1.
        height: Number of rows. It is at least 1.

    """

    key: str
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        """Return the rightmost column."""
        return self.x + self.width - 1

    @property
    def bottom(self) -> int:
        """Return the bottom row."""
        return self.y + self.height - 1

    @property
    def centre_x(self) -> float:
        """Return the horizontal middle."""
        return self.x + (self.width - 1) / 2

    @property
    def centre_y(self) -> float:
        """Return the vertical middle."""
        return self.y + (self.height - 1) / 2

    def contains(self, column: int, row: int) -> bool:
        """Return True when the cell is inside the region."""
        return self.x <= column <= self.right and self.y <= row <= self.bottom
