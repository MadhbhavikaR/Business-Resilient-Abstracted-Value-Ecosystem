"""Route pieces for every edge chain."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph
from brave_tui.tui_canvas.brave_tui_canvas_route_piece import CanvasRoutePiece


class CanvasPieceBuilder:
    """Create one route piece for each consecutive pair in an edge chain."""

    @staticmethod
    def build(
        graph: CanvasLayeredGraph,
        lefts: dict[str, int],
        sizes: dict[str, tuple[int, int]],
    ) -> dict[int, list[CanvasRoutePiece]]:
        """Return the pieces of each edge, in chain order.

        Args:
            graph: Layered graph with the edge chains.
            lefts: Left column of every layer entry.
            sizes: Top-down width and height of every layer entry.

        """
        pieces: dict[int, list[CanvasRoutePiece]] = {}
        for edge_index, chain in graph.chains.items():
            items: list[CanvasRoutePiece] = []
            for upper, lower in zip(chain, chain[1:], strict=False):
                items.append(
                    CanvasRoutePiece(
                        edge_index=edge_index,
                        gap=graph.ranks[upper],
                        upper=upper,
                        lower=lower,
                        x_upper=lefts[upper] + sizes[upper][0] // 2,
                        x_lower=lefts[lower] + sizes[lower][0] // 2,
                    )
                )
            pieces[edge_index] = items
        return pieces
