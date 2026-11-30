"""Draws node boxes and node text into the grid."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_box import CanvasBox
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_grid import CanvasGrid
from brave_tui.tui_canvas.brave_tui_canvas_metrics import CanvasMetrics
from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_ROUNDED = (CanvasShape.ROUNDED, CanvasShape.STADIUM, CanvasShape.DATABASE)


class CanvasNodeDrawer:
    """Draw every node. The selected node uses a heavy border."""

    def __init__(self, glyphs: CanvasGlyphs, metrics: CanvasMetrics) -> None:
        """Store the character set and the text metrics.

        Args:
            glyphs: Character set for borders.
            metrics: Text and size of each node at the render detail level.
        """
        self.glyphs = glyphs
        self.metrics = metrics

    def draw(
        self,
        grid: CanvasGrid,
        diagram: CanvasDiagram,
        nodes: dict[str, CanvasBox],
        selected: str | None,
    ) -> None:
        """Draw each node into the grid.

        Args:
            grid: Target grid.
            diagram: Parsed diagram, for node text and shape.
            nodes: Box of each node, keyed by node id.
            selected: Id of the selected node, or None.
        """
        for node_id, node in diagram.nodes.items():
            box = nodes[node_id]
            role = "selected" if node_id == selected else "node"
            lines = self.metrics.lines(node)
            if self.metrics.is_row:
                grid.lock_text(box.x, box.y, lines[0], role)
                continue
            self._border(grid, box, rounded=node.shape in _ROUNDED, heavy=node_id == selected, role=role)
            for index, line in enumerate(lines):
                x = box.x + (box.width - CanvasText.width(line)) // 2
                grid.lock_text(x, box.y + 1 + index, line, role)

    def _border(self, grid: CanvasGrid, box: CanvasBox, *, rounded: bool, heavy: bool, role: str) -> None:
        """Draw the rectangle border of a box."""
        h, v, tl, tr, bl, br = self.glyphs.box(rounded=rounded, heavy=heavy)
        for x in range(box.x + 1, box.right):
            grid.lock(x, box.y, h, role)
            grid.lock(x, box.bottom, h, role)
        for y in range(box.y + 1, box.bottom):
            grid.lock(box.x, y, v, role)
            grid.lock(box.right, y, v, role)
        grid.lock(box.x, box.y, tl, role)
        grid.lock(box.right, box.y, tr, role)
        grid.lock(box.x, box.bottom, bl, role)
        grid.lock(box.right, box.bottom, br, role)
