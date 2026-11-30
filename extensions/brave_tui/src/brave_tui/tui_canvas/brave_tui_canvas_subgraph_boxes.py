"""Boxes that enclose the nodes of each subgraph."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram


class CanvasSubgraphBoxes:
    """Build one enclosing box for each subgraph that has nodes.

    A box covers every node inside the subgraph, including nested nodes. Each
    subgraph adds padding that grows with its nesting height. Outer boxes
    therefore enclose inner boxes.
    """

    def __init__(self, diagram: CanvasDiagram, pad_c: dict[str, int], pad_f: dict[str, int]) -> None:
        """Store the diagram and the padding of each subgraph.

        Args:
            diagram: Parsed diagram.
            pad_c: Horizontal padding for each subgraph.
            pad_f: Vertical padding for each subgraph.

        """
        self._diagram = diagram
        self._pad_c = pad_c
        self._pad_f = pad_f

    def build(self, node_boxes: dict[str, CanvasBox]) -> dict[str, CanvasBox]:
        """Return the enclosing box of each subgraph that has nodes."""
        boxes: dict[str, CanvasBox] = {}
        for sub_id in self._diagram.subgraphs:
            members = [node_boxes[n] for n in self._diagram.subgraph_nodes(sub_id)]
            if not members:
                continue
            box = members[0]
            for member in members[1:]:
                box = box.union(member)
            boxes[sub_id] = box.expanded(self._pad_c[sub_id], self._pad_f[sub_id])
        return boxes
