"""Draws a laid-out diagram into styled text lines."""

from __future__ import annotations

from rich.text import Text

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_edge_drawer import CanvasEdgeDrawer
from brave_tui.tui_canvas.brave_tui_canvas_glyphs import CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_grid import CanvasGrid
from brave_tui.tui_canvas.brave_tui_canvas_layout import CanvasLayout
from brave_tui.tui_canvas.brave_tui_canvas_metrics import CanvasMetrics
from brave_tui.tui_canvas.brave_tui_canvas_node_drawer import CanvasNodeDrawer
from brave_tui.tui_canvas.brave_tui_canvas_subgraph_drawer import CanvasSubgraphDrawer
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme


class CanvasRenderer:
    """Draw in this order: subgraph frames, edge lines, labels, arrows, nodes, titles.

    Labels draw before arrows, so an arrowhead in a short gap stays visible.
    """

    def __init__(self, glyphs: CanvasGlyphs, theme: CanvasTheme, metrics: CanvasMetrics) -> None:
        """Store the drawing settings.

        Args:
            glyphs: Character set for lines, arrows, and borders.
            theme: Styles per drawing role.
            metrics: Text and size of each node at the render detail level.
        """
        self.glyphs = glyphs
        self.theme = theme
        self.metrics = metrics

    def render(self, diagram: CanvasDiagram, layout: CanvasLayout, selected: str | None = None) -> list[Text]:
        """Return one styled text line per canvas row.

        Args:
            diagram: Parsed diagram.
            layout: Layout of the diagram at the render detail level.
            selected: Id of the node that uses the selected style, or None.
        """
        grid = CanvasGrid(layout.width, layout.height)
        CanvasSubgraphDrawer.draw_frames(grid, layout.subgraphs)
        edges = CanvasEdgeDrawer(self.glyphs)
        edges.draw_lines(grid, diagram, layout)
        CanvasEdgeDrawer.draw_labels(grid, layout)
        edges.draw_arrows(grid, diagram, layout)
        CanvasNodeDrawer(self.glyphs, self.metrics).draw(grid, diagram, layout.nodes, selected)
        CanvasSubgraphDrawer.draw_titles(grid, diagram, layout.subgraphs)
        return [self._line(row) for row in grid.rows(self.glyphs)]

    def _line(self, row: list[tuple[str, str]]) -> Text:
        """Return one row as styled text. Runs of the same role share one style."""
        text = Text(no_wrap=True, end="")
        start = 0
        for index in range(1, len(row) + 1):
            if index == len(row) or row[index][1] != row[start][1]:
                chars = "".join(char for char, _ in row[start:index])
                text.append(chars, style=self.theme.style(row[start][1]))
                start = index
        text.rstrip()
        return text
