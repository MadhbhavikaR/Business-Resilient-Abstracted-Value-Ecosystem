"""Join the route pieces of each edge into one polyline."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph
from brave_tui.tui_canvas.brave_tui_canvas_route_piece import CanvasRoutePiece

Point = tuple[int, int]


class CanvasEdgeRouter:
    """Build the polyline of each edge in the top-down frame.

    Every polyline runs from the original source to the original target. A
    reversed back edge therefore returns its points in reverse order.
    """

    @staticmethod
    def route(
        graph: CanvasLayeredGraph,
        pieces: dict[int, list[CanvasRoutePiece]],
        tops: list[int],
        lane_base: list[int],
        sizes: dict[str, tuple[int, int]],
    ) -> dict[int, list[Point]]:
        """Return the polyline of each edge that has pieces.

        Args:
            graph: Layered graph. It holds the dummy ids and reversed edges.
            pieces: Route pieces of each edge.
            tops: Top row of each layer.
            lane_base: First lane row of each gap.
            sizes: Top-down width and height of every layer entry.

        """
        routes: dict[int, list[Point]] = {}
        for edge_index, items in pieces.items():
            if not items:
                continue
            points: list[Point] = []
            for piece in items:
                for point in CanvasEdgeRouter._piece_points(piece, graph, tops, lane_base, sizes):
                    if not points or points[-1] != point:
                        points.append(point)
            if edge_index in graph.reversed_edges:
                points.reverse()
            routes[edge_index] = points
        return routes

    @staticmethod
    def _piece_points(
        piece: CanvasRoutePiece,
        graph: CanvasLayeredGraph,
        tops: list[int],
        lane_base: list[int],
        sizes: dict[str, tuple[int, int]],
    ) -> list[Point]:
        """Return the corner points of one piece, from the upper to the lower entry."""
        gap = piece.gap
        if piece.upper in graph.dummy_ids:
            out_y = tops[gap]
        else:
            out_y = tops[gap] + sizes[piece.upper][1]
        if piece.lower in graph.dummy_ids:
            in_y = tops[gap + 1]
        else:
            in_y = tops[gap + 1] - 1
        if piece.straight:
            return [(piece.x_upper, out_y), (piece.x_lower, in_y)]
        lane_y = lane_base[gap] + piece.lane
        return [
            (piece.x_upper, out_y),
            (piece.x_upper, lane_y),
            (piece.x_lower, lane_y),
            (piece.x_lower, in_y),
        ]
