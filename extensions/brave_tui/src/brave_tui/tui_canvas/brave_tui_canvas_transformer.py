"""Lark tree transformer that builds a canvas chain."""

from __future__ import annotations

from typing import Any

from lark import Token, Transformer

from brave_tui.tui_canvas.brave_tui_canvas_chain import CanvasChain
from brave_tui.tui_canvas.brave_tui_canvas_edge_ref import CanvasEdgeRef
from brave_tui.tui_canvas.brave_tui_canvas_node_ref import CanvasNodeRef
from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape


class CanvasChainTransformer(Transformer):
    """Convert a parsed statement tree into a ``CanvasChain``.

    Shape rules return ``(CanvasShape, label)`` tuples. Class rules return
    the class name. Label rules return plain text with quotes removed.
    """

    def label(self, items: list[Token]) -> str:
        """Return label text without surrounding quotes."""
        token = items[0]
        if token.type == "QUOTED":
            return str(token)[1:-1]
        return str(token).strip()

    def rect(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a rectangle shape with its label."""
        return CanvasShape.RECTANGLE, items[0]

    def round_shape(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a rounded shape with its label."""
        return CanvasShape.ROUNDED, items[0]

    def stadium(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a stadium shape with its label."""
        return CanvasShape.STADIUM, items[0]

    def database(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a database shape with its label."""
        return CanvasShape.DATABASE, items[0]

    def diamond(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a diamond shape with its label."""
        return CanvasShape.DIAMOND, items[0]

    def hexagon(self, items: list[str]) -> tuple[CanvasShape, str]:
        """Return a hexagon shape with its label."""
        return CanvasShape.HEXAGON, items[0]

    def shape(self, items: list[tuple[CanvasShape, str]]) -> tuple[CanvasShape, str]:
        """Pass through the shape chosen by the matching rule."""
        return items[0]

    def cls(self, items: list[Token]) -> str:
        """Return the class name from a ``:::`` suffix."""
        return str(items[0])

    def node_ref(self, items: list[Any]) -> CanvasNodeRef:
        """Build a node reference from its id, optional shape, and optional class."""
        node_id = str(items[0])
        shape = CanvasShape.RECTANGLE
        label: str | None = None
        class_name: str | None = None
        for item in items[1:]:
            if isinstance(item, tuple):
                shape, label = item
            else:
                class_name = item
        return CanvasNodeRef(node_id, label, shape, class_name)

    def edge_label(self, items: list[str]) -> str:
        """Return the text between the pipes of an edge label."""
        return items[0]

    def edge(self, items: list[Any]) -> CanvasEdgeRef:
        """Build an edge reference from its operator and optional label."""
        operator = str(items[0])
        label = items[1] if len(items) > 1 else None
        return CanvasEdgeRef(operator, label)

    def start(self, items: list[Any]) -> CanvasChain:
        """Collect node and edge references in written order."""
        nodes = tuple(item for item in items if isinstance(item, CanvasNodeRef))
        edges = tuple(item for item in items if isinstance(item, CanvasEdgeRef))
        return CanvasChain(nodes=nodes, edges=edges)
