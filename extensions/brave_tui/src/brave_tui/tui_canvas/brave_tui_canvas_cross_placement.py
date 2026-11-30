"""Horizontal placement of nodes and dummies within each layer."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph

_BASE_GAP = 4


class CanvasCrossPlacement:
    """Assign the left column of every layer entry in the top-down frame.

    Each node moves toward the mean centre of its upper neighbours. It moves
    right when the cursor of its layer requires it. Extra space separates
    neighbours that sit in different subgraphs.
    """

    def __init__(
        self,
        diagram: CanvasDiagram,
        graph: CanvasLayeredGraph,
        sizes: dict[str, tuple[int, int]],
        pad_c: dict[str, int],
    ) -> None:
        """Store the inputs.

        Args:
            diagram: Parsed diagram.
            graph: Layered graph with final layer order.
            sizes: Top-down width and height for every layer entry.
            pad_c: Horizontal padding for each subgraph.

        """
        self._diagram = diagram
        self._graph = graph
        self._sizes = sizes
        self._pad_c = pad_c

    def place(self) -> dict[str, int]:
        """Return the left column of every layer entry."""
        ups = self._upper_neighbours()
        lefts: dict[str, int] = {}
        for layer in self._graph.layers:
            prev: str | None = None
            for node_id in layer:
                width = self._sizes[node_id][0]
                left = self._desired(node_id, ups, lefts, width)
                if prev is not None:
                    floor = lefts[prev] + self._sizes[prev][0] + self._gap(prev, node_id)
                    left = max(left, floor)
                lefts[node_id] = left
                prev = node_id
        return lefts

    def _upper_neighbours(self) -> dict[str, list[str]]:
        """Return the upper neighbours of every layer entry."""
        ups: dict[str, list[str]] = {}
        for chain in self._graph.chains.values():
            for upper, lower in zip(chain, chain[1:], strict=False):
                ups.setdefault(lower, []).append(upper)
        return ups

    def _desired(
        self,
        node_id: str,
        ups: dict[str, list[str]],
        lefts: dict[str, int],
        width: int,
    ) -> int:
        """Return the left column that centres the node under its upper neighbours."""
        neighbours = ups.get(node_id)
        if not neighbours:
            return 0
        centres = [lefts[u] + self._sizes[u][0] // 2 for u in neighbours]
        return sum(centres) // len(centres) - width // 2

    def _gap(self, left_id: str, right_id: str) -> int:
        """Return the free columns between two neighbours in one layer."""
        extra = sum(self._pad_c[sub] + 1 for sub in set(self._chain(left_id)) ^ set(self._chain(right_id)))
        return _BASE_GAP + extra

    def _chain(self, node_id: str) -> list[str]:
        """Return the subgraphs of a real node, or an empty list for a dummy."""
        if node_id in self._diagram.nodes:
            return self._diagram.node_subgraph_chain(node_id)
        return []
