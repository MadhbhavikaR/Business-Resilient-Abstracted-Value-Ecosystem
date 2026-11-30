"""Textual host app that mounts a diagram canvas widget."""

from textual.app import App, ComposeResult

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget


class DiagramCanvasHostApp(App[None]):
    """Host app with one diagram canvas widget with id ``canvas``."""

    def compose(self) -> ComposeResult:
        """Yield the diagram canvas widget.

        Yields:
            The diagram canvas widget.
        """
        yield DiagramCanvasWidget(id="canvas")
