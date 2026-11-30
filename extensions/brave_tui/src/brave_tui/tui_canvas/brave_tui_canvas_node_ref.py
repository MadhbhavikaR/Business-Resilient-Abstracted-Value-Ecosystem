"""Node reference read from one statement."""

from __future__ import annotations

from dataclasses import dataclass

from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape


@dataclass(frozen=True)
class CanvasNodeRef:
    """A node as written in one statement.

    Attributes:
        node_id: Node identifier.
        label: Label text when the statement gave one, otherwise None.
        shape: Shape written in the statement. Rectangle when none is given.
        class_name: Class from a ``:::name`` suffix, or None.

    """

    node_id: str
    label: str | None
    shape: CanvasShape
    class_name: str | None
