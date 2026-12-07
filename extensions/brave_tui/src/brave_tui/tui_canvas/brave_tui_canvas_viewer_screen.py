"""Textual screen for one Mermaid flowchart. Keys move, zoom, search, and inspect nodes."""

from __future__ import annotations

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_node_changed import (
    DiagramCanvasNodeChanged,
)
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Input, Static
from rich.text import Text

from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

_BLINK_SECONDS = 0.6


class CanvasViewerScreen(Screen[None]):
    """Show a canvas with a selected node and an inspector line.

    The screen closes itself with ``q`` or Escape. It does not quit the app, so
    it can run inside the workspace.
    """

    CSS = """
    #brave-tui-canvas-view {
        height: 1fr;
    }
    #brave-tui-canvas-inspector {
        height: auto;
        padding: 0 1;
    }
    #brave-tui-canvas-search {
        display: none;
    }
    #brave-tui-canvas-search.-visible {
        display: block;
    }
    """
    BINDINGS = [
        Binding("q", "close", "Close"),
        Binding("plus,equals_sign", "zoom_in", "Zoom in"),
        Binding("minus", "zoom_out", "Zoom out"),
        Binding("r", "reset_zoom", "Reset zoom"),
        Binding("a", "toggle_animation", "Toggle animation"),
        Binding("slash", "open_search", "Search"),
        Binding("escape", "back", "Back", show=False),
    ]

    def __init__(self, session: CanvasViewerSession, animate: bool) -> None:
        """Store the viewer session.

        Args:
            session: Selection, zoom, and search state for the diagram.
            animate: True blinks the selected node. False keeps it steady.
        """
        super().__init__()
        self._session = session
        self._animate = animate
        self._blink_on = True

    def compose(self) -> ComposeResult:
        """Build the canvas, the inspector, the search box, and the key footer."""
        yield DiagramCanvasWidget(id="brave-tui-canvas-view")
        yield Static(id="brave-tui-canvas-inspector")
        yield Input(placeholder="Search node id or label, then press Enter", id="brave-tui-canvas-search")
        yield Footer()

    def on_mount(self) -> None:
        """Select the first node, draw the canvas, and start the blink timer."""
        self._session.next_node()
        self._redraw()
        canvas = self.query_one(DiagramCanvasWidget)
        canvas.set_back_handler(self.action_back)
        canvas.focus()
        if self._animate:
            self.set_interval(_BLINK_SECONDS, self._toggle_blink)

    def on_diagram_canvas_node_changed(self, message: DiagramCanvasNodeChanged) -> None:
        """Select the node that the pointer or a key chose. Enter or a double click shows the inspector."""
        self._session.select(message.key)
        if message.activated:
            canvas = self.query_one(DiagramCanvasWidget)
            if self._session.activate(canvas.offset):
                canvas.scroll_to(0, 0)
        self._redraw()

    def on_input_submitted(self, message: Input.Submitted) -> None:
        """Search for the text that the user typed, then close the search box."""
        if self._session.search(message.value):
            self._redraw()
            self._show_inspector()
        else:
            self.notify(f"No node matches {message.value!r}.", severity="warning")
        self.action_close_search()

    def action_close(self) -> None:
        """Close the viewer and return to the screen below it."""
        self.dismiss(None)

    def action_back(self) -> None:
        """Hide the search box when it is open. Otherwise close the viewer."""
        if self.query_one("#brave-tui-canvas-search", Input).has_class("-visible"):
            self.action_close_search()
        elif self._session.back():
            self._redraw()
            self.query_one(DiagramCanvasWidget).scroll_to(*self._session.restored_viewport)
        else:
            self.action_close()

    def action_zoom_in(self) -> None:
        """Show more detail."""
        self._session.zoom(1)
        self._redraw()

    def action_zoom_out(self) -> None:
        """Show less detail."""
        self._session.zoom(-1)
        self._redraw()

    def action_reset_zoom(self) -> None:
        """Return to the starting detail level."""
        self._session.reset_zoom()
        self._redraw()

    def action_toggle_animation(self) -> None:
        """Turn the blinking selection on or off."""
        self._animate = not self._animate
        self._blink_on = True
        self._redraw()

    def action_open_search(self) -> None:
        """Show the search box and give it the focus."""
        search = self.query_one("#brave-tui-canvas-search", Input)
        search.add_class("-visible")
        search.value = ""
        search.focus()

    def action_close_search(self) -> None:
        """Hide the search box and return the focus to the canvas."""
        self.query_one("#brave-tui-canvas-search", Input).remove_class("-visible")
        self.query_one(DiagramCanvasWidget).focus()

    def _toggle_blink(self) -> None:
        self._blink_on = not self._blink_on
        self._redraw()

    def _redraw(self) -> None:
        visible = self._blink_on or not self._animate
        canvas = self.query_one(DiagramCanvasWidget)
        canvas.show(self._session.lines(visible), self._session.regions, self._session.selected)
        self._show_inspector()

    def _show_inspector(self) -> None:
        trail = " / ".join(self._session.breadcrumbs)
        self.query_one("#brave-tui-canvas-inspector", Static).update(
            Text(f"{trail} | {self._session.inspect()}")
        )
