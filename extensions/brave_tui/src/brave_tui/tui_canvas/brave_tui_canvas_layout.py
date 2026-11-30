"""Result of the layered layout, in output coordinates."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox


@dataclass
class CanvasLayout:
    """Positions of every node, subgraph, edge, and edge label.

    Attributes:
        width: Canvas width in cells. It includes edge labels.
        height: Canvas height in rows.
        nodes: Box of each node, keyed by node id.
        subgraphs: Box of each subgraph that has nodes, keyed by subgraph id.
        routes: Polyline of each edge, keyed by edge index. Points are ``(x, y)``.
        labels: Label anchor and text of each labelled edge, keyed by edge index.
        warnings: Non-fatal notices from the layout.

    """

    width: int = 0
    height: int = 0
    nodes: dict[str, CanvasBox] = field(default_factory=dict)
    subgraphs: dict[str, CanvasBox] = field(default_factory=dict)
    routes: dict[int, list[tuple[int, int]]] = field(default_factory=dict)
    labels: dict[int, tuple[int, int, str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
