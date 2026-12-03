"""Binds one canvas session to a canvas widget that sits inside a workspace screen."""

from __future__ import annotations

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget

from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession


class CanvasInlineDiagram:
    """Draw a canvas session in a widget and redraw it when the selection changes."""

    def __init__(self, session: CanvasViewerSession, widget: DiagramCanvasWidget) -> None:
        """Store the session and the widget. Call ``attach`` to start drawing.

        Args:
            session: Selection and layout state for the diagram.
            widget: Canvas widget in the workspace screen. It must run on the app thread.
        """
        self._session = session
        self._widget = widget

    def attach(self) -> None:
        """Select the first node, draw the diagram, and redraw on every selection or zoom."""
        self._widget.set_selection_handler(self._on_selected)
        self._widget.set_zoom_handler(self._on_zoom)
        set_back_handler = getattr(self._widget, "set_back_handler", None)
        if callable(set_back_handler):
            set_back_handler(self._on_back)
        self._session.next_node()
        self._redraw()

    def _on_selected(self, key: str, activated: bool) -> None:
        self._session.select(key)
        if activated and self._session.activate(self._widget.offset):
            self._widget.scroll_to(0, 0)
        self._redraw()

    def _on_back(self) -> None:
        if self._session.back():
            self._redraw()
            self._widget.scroll_to(*self._session.restored_viewport)

    def _on_zoom(self, delta: int) -> None:
        if delta == 0:
            self._session.reset_zoom()
        else:
            self._session.zoom(delta)
        self._redraw()

    def _redraw(self) -> None:
        self._widget.show(self._session.lines(), self._session.regions, self._session.selected)
