"""Draws subgraph borders and titles into the grid."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_grid import CanvasGrid
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_TITLE_MARGIN = 4


class CanvasSubgraphDrawer:
    """Draw subgraph frames first and titles last, so titles stay visible."""

    @staticmethod
    def draw_frames(grid: CanvasGrid, subgraphs: dict[str, CanvasBox]) -> None:
        """Draw the frame of each subgraph as line segments.

        Args:
            grid: Target grid.
            subgraphs: Box of each subgraph, keyed by subgraph id.
        """
        for box in subgraphs.values():
            corners = [
                (box.x, box.y),
                (box.right, box.y),
                (box.right, box.bottom),
                (box.x, box.bottom),
                (box.x, box.y),
            ]
            grid.connect(corners, CanvasLineStyle.SOLID, "subgraph")

    @staticmethod
    def draw_titles(grid: CanvasGrid, diagram: CanvasDiagram, subgraphs: dict[str, CanvasBox]) -> None:
        """Write each subgraph title into its top frame, cut to the frame width.

        Args:
            grid: Target grid.
            diagram: Parsed diagram, for the title text.
            subgraphs: Box of each subgraph, keyed by subgraph id.
        """
        for sub_id, box in subgraphs.items():
            room = box.width - _TITLE_MARGIN
            if room < 1:
                continue
            title = CanvasText.truncate(diagram.subgraphs[sub_id].title, room)
            grid.lock_text(box.x + 2, box.y, title, "title")
