"""Draws edge routes, arrowheads, and edge labels into the grid."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_grid import CanvasGrid
from brave_tui.tui_canvas.brave_tui_canvas_layout import CanvasLayout


class CanvasEdgeDrawer:
    """Draw every edge. The arrowhead points into the target box."""

    def __init__(self, glyphs: CanvasGlyphs) -> None:
        """Store the character set.

        Args:
            glyphs: Character set for arrowheads.
        """
        self.glyphs = glyphs

    @staticmethod
    def draw_lines(grid: CanvasGrid, diagram: CanvasDiagram, layout: CanvasLayout) -> None:
        """Draw each route line.

        Args:
            grid: Target grid.
            diagram: Parsed diagram, for edge style.
            layout: Layout with the routes.
        """
        for edge in diagram.edges:
            points = layout.routes.get(edge.index)
            if points:
                grid.connect(points, edge.style, "edge")

    def draw_arrows(self, grid: CanvasGrid, diagram: CanvasDiagram, layout: CanvasLayout) -> None:
        """Draw one arrowhead at the target end of each arrow edge.

        Args:
            grid: Target grid.
            diagram: Parsed diagram, for arrow flags.
            layout: Layout with the routes and node boxes.
        """
        for edge in diagram.edges:
            points = layout.routes.get(edge.index)
            if points and edge.arrow:
                end_x, end_y = points[-1]
                direction = self._direction_into(layout.nodes[edge.target], end_x, end_y)
                grid.lock(end_x, end_y, self.glyphs.arrow(direction), "arrow")

    @staticmethod
    def draw_labels(grid: CanvasGrid, layout: CanvasLayout) -> None:
        """Write each edge label at its anchor.

        Args:
            grid: Target grid.
            layout: Layout with the label anchors.
        """
        for x, y, text in layout.labels.values():
            grid.lock_text(x, y, text, "label")

    @staticmethod
    def _direction_into(box: CanvasBox, x: int, y: int) -> str:
        """Return the direction from a route end point toward its target box."""
        if y < box.y:
            return "down"
        if y > box.bottom:
            return "up"
        if x < box.x:
            return "right"
        return "left"
