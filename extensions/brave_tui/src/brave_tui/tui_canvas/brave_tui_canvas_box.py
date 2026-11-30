"""Rectangle on the character grid."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasBox:
    """Rectangle with a top-left corner, a width, and a height in cells.

    Attributes:
        x: Left column.
        y: Top row.
        width: Number of columns. It is at least 1.
        height: Number of rows. It is at least 1.

    """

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
    def centre_x(self) -> int:
        """Return the column at the middle of the box."""
        return self.x + self.width // 2

    def union(self, other: CanvasBox) -> CanvasBox:
        """Return the smallest box that contains both boxes."""
        left = min(self.x, other.x)
        top = min(self.y, other.y)
        right = max(self.right, other.right)
        bottom = max(self.bottom, other.bottom)
        return CanvasBox(left, top, right - left + 1, bottom - top + 1)

    def expanded(self, cross: int, flow: int) -> CanvasBox:
        """Return the box grown by ``cross`` columns and ``flow`` rows on each side."""
        return CanvasBox(
            self.x - cross,
            self.y - flow,
            self.width + 2 * cross,
            self.height + 2 * flow,
        )

    def overlaps(self, other: CanvasBox) -> bool:
        """Return True when the two boxes share at least one cell."""
        return not (
            self.right < other.x or other.right < self.x or self.bottom < other.y or other.bottom < self.y
        )
