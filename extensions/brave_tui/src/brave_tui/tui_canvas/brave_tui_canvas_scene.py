"""A laid-out diagram that can be drawn again with a different selection."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_layout import CanvasLayout
from brave_tui.tui_canvas.brave_tui_canvas_render_result import CanvasRenderResult
from brave_tui.tui_canvas.brave_tui_canvas_renderer import CanvasRenderer


class CanvasScene:
    """Hold one layout so that the viewer can redraw it without layout work."""

    def __init__(
        self,
        diagram: CanvasDiagram,
        detail: CanvasDetailLevel,
        layout: CanvasLayout,
        renderer: CanvasRenderer,
        warnings: tuple[str, ...],
    ) -> None:
        """Store the laid-out diagram.

        Args:
            diagram: Parsed diagram that the layout uses.
            detail: Detail level of the layout.
            layout: Node, subgraph, and edge positions.
            renderer: Draws the layout into text rows.
            warnings: Notices from parsing and the service.
        """
        self._diagram = diagram
        self._detail = detail
        self._layout = layout
        self._renderer = renderer
        self._warnings = warnings

    @property
    def diagram(self) -> CanvasDiagram:
        """Return the parsed diagram."""
        return self._diagram

    @property
    def detail(self) -> CanvasDetailLevel:
        """Return the detail level of the layout."""
        return self._detail

    @property
    def layout(self) -> CanvasLayout:
        """Return the node, subgraph, and edge positions."""
        return self._layout

    def draw(self, selected: str | None = None) -> CanvasRenderResult:
        """Return the rows with one node in the selected style.

        Args:
            selected: Id of the node to highlight, or None.
        """
        lines = self._renderer.render(self._diagram, self._layout, selected)
        return CanvasRenderResult(
            lines=tuple(lines),
            detail=self._detail,
            warnings=tuple([*self._warnings, *self._layout.warnings]),
        )
