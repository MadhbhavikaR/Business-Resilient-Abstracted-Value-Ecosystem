"""Layered layout: from parsed diagram and node sizes to positioned boxes and routes."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_axis import CanvasAxis
from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_cross_placement import CanvasCrossPlacement
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_edge_router import CanvasEdgeRouter
from brave_tui.tui_canvas.brave_tui_canvas_flow_placement import CanvasFlowPlacement
from brave_tui.tui_canvas.brave_tui_canvas_lane_allocator import CanvasLaneAllocator
from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph
from brave_tui.tui_canvas.brave_tui_canvas_layering import CanvasLayering
from brave_tui.tui_canvas.brave_tui_canvas_layout import CanvasLayout
from brave_tui.tui_canvas.brave_tui_canvas_ordering import CanvasOrdering
from brave_tui.tui_canvas.brave_tui_canvas_piece_builder import CanvasPieceBuilder
from brave_tui.tui_canvas.brave_tui_canvas_route_piece import CanvasRoutePiece
from brave_tui.tui_canvas.brave_tui_canvas_subgraph_boxes import CanvasSubgraphBoxes
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

Point = tuple[int, int]
_LABEL_OFFSET = 2


class CanvasLayoutEngine:
    """Run the layered layout and return a ``CanvasLayout`` in output coordinates.

    The engine works in a top-down frame and maps the result to the requested
    direction at the end. Sizes come from the caller. They already include
    the detail level.
    """

    def layout(self, diagram: CanvasDiagram, sizes: dict[str, tuple[int, int]]) -> CanvasLayout:
        """Return the positions of the nodes, subgraphs, edges, and labels.

        Args:
            diagram: Parsed diagram.
            sizes: Output width and height of every node, keyed by node id.

        """
        if not diagram.nodes:
            return CanvasLayout()
        graph = CanvasLayering().build(diagram)
        CanvasOrdering().order(diagram, graph)
        horizontal = diagram.direction.is_horizontal
        tb = {n: (h, w) if horizontal else (w, h) for n, (w, h) in sizes.items()}
        for dummy in graph.dummy_ids:
            tb[dummy] = (1, 1)
        pad_f = {s: diagram.subgraph_height(s) + 1 for s in diagram.subgraphs}
        pad_c = {s: 2 * value for s, value in pad_f.items()}
        depth = max(pad_f.values(), default=0)

        lefts = CanvasCrossPlacement(diagram, graph, tb, pad_c).place()
        pieces = CanvasPieceBuilder.build(graph, lefts, tb)
        lane_counts = [
            CanvasLaneAllocator.allocate([p for items in pieces.values() for p in items if p.gap == gap])
            for gap in range(len(graph.layers) - 1)
        ]
        thickness = [max(tb[n][1] for n in layer) for layer in graph.layers]
        tops, lane_base = CanvasFlowPlacement.place(
            thickness, lane_counts, depth, self._label_rows(diagram, graph, pieces)
        )
        routes = CanvasEdgeRouter.route(graph, pieces, tops, lane_base, tb)
        nodes = {n: CanvasBox(lefts[n], tops[graph.ranks[n]], *tb[n]) for n in diagram.nodes}
        subgraphs = CanvasSubgraphBoxes(diagram, pad_c, pad_f).build(nodes)

        shift_x, shift_y = self._origin(nodes, subgraphs, routes)
        nodes = {n: self._move(box, shift_x, shift_y) for n, box in nodes.items()}
        subgraphs = {s: self._move(box, shift_x, shift_y) for s, box in subgraphs.items()}
        routes = {e: [(x + shift_x, y + shift_y) for x, y in pts] for e, pts in routes.items()}
        axis = CanvasAxis(diagram.direction, *self._extent(nodes, subgraphs, routes))
        nodes = {n: axis.box(box) for n, box in nodes.items()}
        subgraphs = {s: axis.box(box) for s, box in subgraphs.items()}
        routes = {e: [axis.point(x, y) for x, y in pts] for e, pts in routes.items()}
        width, height = self._extent(nodes, subgraphs, routes)

        layout = CanvasLayout(width=width, height=height, nodes=nodes, subgraphs=subgraphs, routes=routes)
        layout.labels = self._labels(diagram, layout)
        for x, _, text in layout.labels.values():
            layout.width = max(layout.width, x + CanvasText.width(text))
        layout.warnings = self._overlaps(diagram, layout)
        return layout

    @staticmethod
    def _label_rows(
        diagram: CanvasDiagram,
        graph: CanvasLayeredGraph,
        pieces: dict[int, list[CanvasRoutePiece]],
    ) -> list[int]:
        """Return one extra row for each gap that carries a labelled edge."""
        labelled = {edge.index for edge in diagram.edges if edge.label}
        gaps = {piece.gap for index, items in pieces.items() if index in labelled for piece in items}
        return [1 if gap in gaps else 0 for gap in range(len(graph.layers) - 1)]

    @staticmethod
    def _origin(
        nodes: dict[str, CanvasBox],
        subgraphs: dict[str, CanvasBox],
        routes: dict[int, list[Point]],
    ) -> tuple[int, int]:
        """Return the offset that moves the top-left corner of all geometry to zero."""
        xs = [b.x for b in nodes.values()] + [b.x for b in subgraphs.values()]
        ys = [b.y for b in nodes.values()] + [b.y for b in subgraphs.values()]
        for points in routes.values():
            xs.extend(x for x, _ in points)
            ys.extend(y for _, y in points)
        return -min(xs), -min(ys)

    @staticmethod
    def _extent(
        nodes: dict[str, CanvasBox],
        subgraphs: dict[str, CanvasBox],
        routes: dict[int, list[Point]],
    ) -> tuple[int, int]:
        """Return the width and height that contain all geometry."""
        rights = [b.right for b in nodes.values()] + [b.right for b in subgraphs.values()]
        bottoms = [b.bottom for b in nodes.values()] + [b.bottom for b in subgraphs.values()]
        for points in routes.values():
            rights.extend(x for x, _ in points)
            bottoms.extend(y for _, y in points)
        return max(rights) + 1, max(bottoms) + 1

    @staticmethod
    def _move(box: CanvasBox, dx: int, dy: int) -> CanvasBox:
        """Return the box moved by an offset."""
        return CanvasBox(box.x + dx, box.y + dy, box.width, box.height)

    @staticmethod
    def _labels(diagram: CanvasDiagram, layout: CanvasLayout) -> dict[int, tuple[int, int, str]]:
        """Place each edge label on its longest horizontal run, or beside its longest vertical run."""
        labels: dict[int, tuple[int, int, str]] = {}
        for edge in diagram.edges:
            if not edge.label or edge.index not in layout.routes:
                continue
            text = " ".join(edge.label.split())
            anchor = CanvasLayoutEngine._anchor(layout.routes[edge.index], CanvasText.width(text))
            labels[edge.index] = (anchor[0], anchor[1], text)
        return labels

    @staticmethod
    def _anchor(points: list[Point], length: int) -> Point:
        """Return the top-left cell for a label on the route."""
        best_h: tuple[int, Point] | None = None
        best_v: tuple[int, Point] | None = None
        for (x1, y1), (x2, y2) in zip(points, points[1:], strict=False):
            if y1 == y2 and x1 != x2:
                span = abs(x2 - x1)
                mid = ((min(x1, x2) + max(x1, x2)) // 2, y1)
                if best_h is None or span > best_h[0]:
                    best_h = (span, mid)
            elif x1 == x2 and y1 != y2:
                span = abs(y2 - y1)
                mid = (x1, (min(y1, y2) + max(y1, y2)) // 2)
                if best_v is None or span > best_v[0]:
                    best_v = (span, mid)
        if best_h is not None:
            mid_x, row = best_h[1]
            return max(0, mid_x - length // 2), row
        if best_v is not None:
            col, mid_y = best_v[1]
            return col + _LABEL_OFFSET, mid_y
        return max(0, points[0][0]), points[0][1]

    @staticmethod
    def _overlaps(diagram: CanvasDiagram, layout: CanvasLayout) -> list[str]:
        """Return a warning for each subgraph box that covers a node outside it."""
        warnings: list[str] = []
        for sub_id, box in layout.subgraphs.items():
            members = set(diagram.subgraph_nodes(sub_id))
            for node_id, node_box in layout.nodes.items():
                if node_id not in members and box.overlaps(node_box):
                    warnings.append(f"subgraph {sub_id!r} box overlaps node {node_id!r}")
        return warnings
