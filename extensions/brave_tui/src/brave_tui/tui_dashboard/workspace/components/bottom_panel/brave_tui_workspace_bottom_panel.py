"""Read-only, colored transcript panel shown between workspace content and command center."""

from __future__ import annotations

from collections.abc import Callable

from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import RichLog, Static

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_transcript import (
    BottomPanelTranscript,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_session import (
    LiveTerminalSession,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_view import (
    LiveTerminalView,
)

DEFAULT_TITLE = "Output"
LIVE_TITLE = "Live terminal · ctrl+q exits"
_LOG_ID = "#workspace-bottom-panel-text"


class WorkspaceBottomPanel(Vertical):
    """Selectable, read-only output transcript. Visible by default and takes the free height."""

    def __init__(self) -> None:
        super().__init__(id="workspace-bottom-panel")
        self._transcript = BottomPanelTranscript()
        self._live_view: LiveTerminalView | None = None
        self._on_live_exit: Callable[[], None] | None = None
        self._requested_visible = True
        self._suspend_reasons: set[str] = set()
        self._redraw_pending = False

    def compose(self) -> ComposeResult:
        yield Static(self._title_text(), id="workspace-bottom-panel-title")
        yield RichLog(id="workspace-bottom-panel-text", wrap=True, markup=False, highlight=False)

    def on_mount(self) -> None:
        self.call_after_refresh(self._redraw)

    def on_resize(self, _event: events.Resize) -> None:
        # Boxes are rendered at the log width, so they must be rebuilt after each resize.
        self.call_after_refresh(self._redraw)

    @property
    def live_active(self) -> bool:
        return self._live_view is not None

    def set_suspended(self, reason: str, suspended: bool) -> None:
        """Hide and disable the panel while a screen such as a popup or page is loaded.

        Each reason is tracked on its own. The panel shows again only when no reason is left.
        """
        if suspended:
            self._suspend_reasons.add(reason)
        else:
            self._suspend_reasons.discard(reason)
        self._apply_visibility()

    def start_live(self, session: LiveTerminalSession, on_exit: Callable[[], None]) -> None:
        """Replace the transcript with a live terminal until it ends. Calls ``on_exit`` once."""
        if self._live_view is not None:
            raise RuntimeError("A live terminal is already running.")
        self._on_live_exit = on_exit
        self._live_view = LiveTerminalView(session, self._end_live)
        self.query_one(_LOG_ID, RichLog).display = False
        self.mount(self._live_view, before=_LOG_ID)
        self.query_one("#workspace-bottom-panel-title", Static).update(LIVE_TITLE)
        self._show()

    def append_block(self, block: BottomPanelBlock) -> None:
        self._transcript.append(block)
        self._redraw()
        self._show()

    def show_text(self, title: str, text: str) -> None:
        self._transcript.clear()
        self._transcript.append(BottomPanelBlock(header=title, body=text))
        self._redraw()
        self._show()

    def snapshot_blocks(self) -> list[dict[str, object]]:
        return self._transcript.snapshot()

    def load_blocks(self, blocks: list[dict[str, object]]) -> None:
        """Replace the transcript with saved blocks. An empty list shows the empty state."""
        self._transcript.restore(blocks)
        self._redraw()

    def toggle_expanded(self) -> None:
        if not self._is_shown:
            return
        self._transcript.toggle_expanded()
        self._redraw()

    def hide_panel(self) -> None:
        self._requested_visible = False
        self._apply_visibility()

    def _show(self) -> None:
        self._requested_visible = True
        self._apply_visibility()

    @property
    def _is_shown(self) -> bool:
        return self._requested_visible and not self._suspend_reasons

    def _apply_visibility(self) -> None:
        shown = self._is_shown
        self.display = shown
        if shown and self._redraw_pending:
            # Defer until layout has the panel width, so the boxes span the full panel.
            self.call_after_refresh(self._redraw)

    def _end_live(self) -> None:
        view = self._live_view
        if view is None:
            return
        self._live_view = None
        view.remove()
        self.query_one(_LOG_ID, RichLog).display = True
        self._redraw()
        callback, self._on_live_exit = self._on_live_exit, None
        if callback is not None:
            callback()

    def _title_text(self) -> str:
        return DEFAULT_TITLE

    def _redraw(self) -> None:
        if not self.is_mounted:
            self._redraw_pending = True
            return
        if self._live_view is not None:
            return
        if not self._is_shown:
            # Keep output in the transcript. Render it once the panel is shown again.
            self._redraw_pending = True
            return
        self._redraw_pending = False
        self.query_one("#workspace-bottom-panel-title", Static).update(self._title_text())
        log = self.query_one(_LOG_ID, RichLog)
        log.clear()
        width = log.scrollable_content_region.width
        for line in self._transcript.render():
            log.write(line, width=width or None)
