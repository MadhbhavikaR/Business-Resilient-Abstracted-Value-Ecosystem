"""Map layout coordinates from the flow-down frame to the requested direction."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection


class CanvasAxis:
    """Convert points and boxes from the top-down frame to the output frame.

    The top-down frame has ``x`` across the flow and ``y`` along the flow.
    The first rank sits at the top. Pass the top-down size of the canvas.
    """

    def __init__(self, direction: CanvasDirection, width: int, height: int) -> None:
        """Store the direction and the top-down canvas size.

        Args:
            direction: Requested flow direction.
            width: Top-down width in cells.
            height: Top-down height in cells.

        """
        self._direction = direction
        self._width = width
        self._height = height

    def point(self, x: int, y: int) -> tuple[int, int]:
        """Return the output position of a top-down point."""
        if self._direction is CanvasDirection.TB:
            return x, y
        if self._direction is CanvasDirection.BT:
            return x, self._height - 1 - y
        if self._direction is CanvasDirection.LR:
            return y, x
        return self._height - 1 - y, x

    def box(self, box: CanvasBox) -> CanvasBox:
        """Return the output position of a top-down box."""
        if self._direction is CanvasDirection.TB:
            return box
        if self._direction is CanvasDirection.BT:
            return CanvasBox(box.x, self._height - box.y - box.height, box.width, box.height)
        if self._direction is CanvasDirection.LR:
            return CanvasBox(box.y, box.x, box.height, box.width)
        return CanvasBox(self._height - box.y - box.height, box.x, box.height, box.width)
