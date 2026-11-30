"""Edge of a parsed canvas diagram."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle


@dataclass
class CanvasEdge:
    """One flow edge between two nodes.

    Attributes:
        index: Position in source order. It identifies the edge in layout output.
        source: Source node id.
        target: Target node id.
        label: Edge label, or None.
        style: Stroke style.
        arrow: True when the edge ends in an arrowhead.
        line: One-based source line.
        metadata: Caller-supplied values. The parser never sets them.

    """

    index: int
    source: str
    target: str
    label: str | None = None
    style: CanvasLineStyle = CanvasLineStyle.SOLID
    arrow: bool = True
    line: int | None = None
    metadata: dict[str, object] = field(default_factory=dict)
