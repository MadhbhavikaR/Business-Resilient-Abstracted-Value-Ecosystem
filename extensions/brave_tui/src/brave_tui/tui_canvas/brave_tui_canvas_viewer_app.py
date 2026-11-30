"""Stand-alone app for ``canvas:tui``. It shows the viewer screen and exits when the screen closes."""

from __future__ import annotations

from textual.app import App

from brave_tui.tui_canvas.brave_tui_canvas_viewer_screen import CanvasViewerScreen
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession


class CanvasViewerApp(App[None]):
    """Run the canvas viewer as the only screen of a terminal session."""

    TITLE = "BRAVE canvas"

    def __init__(self, session: CanvasViewerSession, animate: bool) -> None:
        """Store the viewer session.

        Args:
            session: Selection, zoom, and search state for the diagram.
            animate: True blinks the selected node. False keeps it steady.
        """
        super().__init__()
        self._session = session
        self._animate = animate

    def on_mount(self) -> None:
        """Push the viewer screen. Closing it exits the app."""
        self.push_screen(CanvasViewerScreen(self._session, self._animate), callback=lambda _: self.exit())
