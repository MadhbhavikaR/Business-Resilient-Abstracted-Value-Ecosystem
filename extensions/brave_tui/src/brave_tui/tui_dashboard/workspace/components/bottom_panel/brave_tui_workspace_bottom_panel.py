"""Read-only, colored transcript panel shown between workspace content and command center."""

from __future__ import annotations

from collections.abc import Callable

from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block_view import (
    BottomPanelBox,
    BottomPanelBlockView,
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
        yield VerticalScroll(id="workspace-bottom-panel-text")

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
        self.query_one(_LOG_ID, VerticalScroll).display = False
        self.mount(self._live_view, before=_LOG_ID)
        self.query_one("#workspace-bottom-panel-title", Static).update(LIVE_TITLE)
        self._show()

    def append_block(self, block: BottomPanelBlock) -> None:
        patchable = self._can_patch() and not self._transcript.is_empty
        drop_oldest = self._transcript.is_full
        self._transcript.append(block)
        if patchable:
            self._append_view(drop_oldest)
        else:
            self._redraw()
        self._show()

    def replace_last_block(self, block: BottomPanelBlock) -> None:
        patchable = self._can_patch() and not self._transcript.is_empty
        self._transcript.replace_last(block)
        if patchable:
            self._update_view(len(self._transcript.blocks) - 1)
        else:
            self._redraw()
        self._show()

    def append_text(self, title: str, text: str) -> None:
        self.append_block(BottomPanelBlock(header=title, body=text))

    def snapshot_blocks(self) -> list[dict[str, object]]:
        return self._transcript.snapshot()

    def load_blocks(self, blocks: list[dict[str, object]]) -> None:
        """Replace the transcript with saved blocks. An empty list shows the empty state."""
        self._transcript.restore(blocks)
        self._redraw()

    def toggle_expanded(self) -> None:
        """Expand or collapse the selected box, or the newest box when none is selected."""
        if not self._is_shown:
            return
        index = self._transcript.toggle_selected_index()
        if index is not None:
            self._refresh_view(index)

    def on_bottom_panel_box_toggle_requested(self, event: BottomPanelBox.ToggleRequested) -> None:
        event.stop()
        if not self._is_shown:
            return
        self._transcript.select_and_toggle(event.index)
        self._refresh_view(event.index)

    def newest_block_text(self) -> str | None:
        blocks = self._transcript.blocks
        if not blocks:
            return None
        return blocks[-1].plain_text()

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
        self.query_one(_LOG_ID, VerticalScroll).display = True
        self._redraw()
        callback, self._on_live_exit = self._on_live_exit, None
        if callback is not None:
            callback()

    def _title_text(self) -> str:
        return DEFAULT_TITLE

    def _block_views(self) -> list[BottomPanelBlockView]:
        container = self.query_one(_LOG_ID, VerticalScroll)
        return [child for child in container.children if isinstance(child, BottomPanelBlockView)]

    def _can_patch(self) -> bool:
        """Return True when the rendered boxes match the transcript, so one box can change in place."""
        if not self.is_mounted or self._live_view is not None or not self._is_shown or self._redraw_pending:
            return False
        return len(self._block_views()) == len(self._transcript.blocks)

    def _append_view(self, drop_oldest: bool) -> None:
        container = self.query_one(_LOG_ID, VerticalScroll)
        views = self._block_views()
        if drop_oldest:
            # The transcript dropped its oldest block, so the remaining boxes move up one index.
            views[0].remove()
            views = views[1:]
            for index, view in enumerate(views):
                view.set_index(index)
        block, expanded = self._transcript.entries()[-1]
        container.mount(BottomPanelBlockView(block, expanded, len(views)))
        container.call_after_refresh(container.scroll_end, animate=False)

    def _update_view(self, index: int) -> None:
        container = self.query_one(_LOG_ID, VerticalScroll)
        block, expanded = self._transcript.entries()[index]
        self._block_views()[index].show_block(block, expanded)
        container.call_after_refresh(container.scroll_end, animate=False)

    def _refresh_view(self, index: int) -> None:
        if self._can_patch():
            self._update_view(index)
        else:
            self._redraw()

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
        container = self.query_one(_LOG_ID, VerticalScroll)
        container.remove_children()
        entries = self._transcript.entries()
        if not entries:
            container.mount(Static(self._transcript.empty_text()))
            return
        container.mount_all(
            [BottomPanelBlockView(block, expanded, index) for index, (block, expanded) in enumerate(entries)]
        )
        container.call_after_refresh(container.scroll_end, animate=False)
