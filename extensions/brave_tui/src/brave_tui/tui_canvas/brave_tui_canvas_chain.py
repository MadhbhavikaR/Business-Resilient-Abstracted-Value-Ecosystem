"""One chained statement: node, edge, node, and so on."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_edge_ref import CanvasEdgeRef
from brave_tui.tui_canvas.brave_tui_canvas_node_ref import CanvasNodeRef


@dataclass(frozen=True)
class CanvasChain:
    """A statement such as ``A --> B -.-> C``.

    Attributes:
        nodes: Node references in written order. There is one more node than edges.
        edges: Edge references in written order.

    """

    nodes: tuple[CanvasNodeRef, ...] = field(default=())
    edges: tuple[CanvasEdgeRef, ...] = field(default=())
