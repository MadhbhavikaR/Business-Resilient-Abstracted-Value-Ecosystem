"""Sessions sidebar: search, session cards, and key handling. Lives beside the workspace."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.events import Key
from textual.widgets import Input, Static

from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_card_widget import (
    SessionCardWidget,
)
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_model import (
    SessionSidebarModel,
)
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_source import (
    SessionSidebarSource,
)

TITLE_TEXT = "Sessions"
SEARCH_PLACEHOLDER = "Search sessions (name, id, or folder)"
RENAME_PLACEHOLDER = "New session name (enter: save, escape: cancel)"
KEYS_TEXT = "ctrl+r show/hide  f2 rename  ctrl+d delete  up/down select  enter switch"
EMPTY_TEXT = "No sessions yet. Use /session:new to start one."
NO_MATCH_TEXT = "No sessions match the search."
UNAVAILABLE_TEXT = "sessions unavailable: BRAVE secret store is not configured"
CURRENT_DELETE_TEXT = "The active session cannot be deleted. Switch to another session first."
CONFIRM_DELETE_TEXT = "Press ctrl+d again (or click X) to delete {name}."
RENAME_HELP_TEXT = "Type the new name, then press enter."
SEARCH_ID = "#session-sidebar-search"
LIST_ID = "#session-sidebar-list"
MESSAGE_ID = "#session-sidebar-message"
COMMAND_INPUT_ID = "#command-input"


class SessionSidebarWidget(Vertical):
    """Lists sessions as cards, newest first. Keys: see KEYS_TEXT."""

    DEFAULT_CSS = """
    SessionSidebarWidget {
        width: 38;
        height: 1fr;
        padding: 0 1;
        border: round #6fc7ff;
    }
    SessionSidebarWidget > #session-sidebar-title {
        height: auto;
        text-style: bold;
        color: #88dfff;
    }
    SessionSidebarWidget > #session-sidebar-search {
        height: 3;
    }
    SessionSidebarWidget > #session-sidebar-list {
        height: 1fr;
        scrollbar-color: #bde0fe;
        scrollbar-color-hover: #cdb4db;
        scrollbar-background: #1e2233;
        scrollbar-background-hover: #1e2233;
    }
    SessionSidebarWidget > #session-sidebar-message {
        height: auto;
        color: $text-muted;
    }
    SessionSidebarWidget > #session-sidebar-keys {
        height: auto;
        color: $text-muted;
    }
    """

    def __init__(self) -> None:
        super().__init__(id="session-sidebar")
        self._source: SessionSidebarSource | None = None
        self._model = SessionSidebarModel()
        self._renaming_id: str | None = None
        self._pending_delete_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Static(TITLE_TEXT, id="session-sidebar-title")
        yield Input(placeholder=SEARCH_PLACEHOLDER, id="session-sidebar-search")
        yield VerticalScroll(id="session-sidebar-list", can_focus=False)
        yield Static("", id="session-sidebar-message")
        yield Static(KEYS_TEXT, id="session-sidebar-keys")

    def on_mount(self) -> None:
        self.refresh_sessions()

    def bind(self, source: SessionSidebarSource) -> None:
        """Connect the sidebar to the session store. Safe before or after mount."""
        self._source = source
        if self.is_mounted:
            self.refresh_sessions()

    def show(self) -> None:
        self.display = True
        self.refresh_sessions()
        self.query_one(SEARCH_ID, Input).focus()

    def hide(self) -> None:
        self.display = False
        self._pending_delete_id = None
        self._focus_command_input()

    def toggle(self) -> None:
        if self.display:
            self.hide()
        else:
            self.show()

    def refresh_if_shown(self) -> None:
        """Reload the list after a command may change sessions. Hidden lists reload on show."""
        if self.display:
            self.refresh_sessions()

    def refresh_sessions(self, note: str = "") -> None:
        if self._source is None:
            self._model.load([], None)
        else:
            self._model.load(self._source.records(), self._source.current_id())
        self.call_later(self._rebuild_card_list, note)

    async def _rebuild_card_list(self, note: str) -> None:
        card_list = self.query_one(LIST_ID, VerticalScroll)
        await card_list.remove_children()
        if self._source is None:
            self._set_message(UNAVAILABLE_TEXT)
            return
        records = self._model.records()
        selected = self._model.selected()
        cards = [
            SessionCardWidget(
                record,
                is_current=self._model.is_current(record),
                is_selected=selected is not None and record.session_id == selected.session_id,
            )
            for record in records
        ]
        if cards:
            await card_list.mount_all(cards)
        if not records:
            self._set_message(EMPTY_TEXT if self._model.total == 0 else NO_MATCH_TEXT)
        else:
            self._set_message(note)

    def _update_selection_marks(self) -> None:
        selected = self._model.selected()
        for card in self.query(SessionCardWidget):
            is_selected = selected is not None and card.session_id == selected.session_id
            card.set_class(is_selected, "-selected")

    def _set_message(self, text: str) -> None:
        self.query_one(MESSAGE_ID, Static).update(text)

    def _focus_command_input(self) -> None:
        self.screen.query_one(COMMAND_INPUT_ID, Input).focus()

    # Search and rename share one Input. Changes while renaming are not filters.
    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "session-sidebar-search":
            return
        event.stop()
        if self._renaming_id is not None:
            return
        self._model.set_query(event.value)
        self.call_later(self._rebuild_card_list, "")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "session-sidebar-search":
            return
        event.stop()
        if self._renaming_id is not None:
            self._finish_rename(event.value)
        else:
            self._switch_selected()

    def on_session_card_widget_selected(self, event: SessionCardWidget.Selected) -> None:
        event.stop()
        self._model.select_session(event.session_id)
        self._switch_selected()

    def on_session_card_widget_delete_requested(self, event: SessionCardWidget.DeleteRequested) -> None:
        event.stop()
        self._model.select_session(event.session_id)
        self._request_delete()

    def on_key(self, event: Key) -> None:
        if self.run_shortcut(event.key):
            event.stop()

    def run_shortcut(self, key: str) -> bool:
        """Run a sidebar shortcut. Return True when the key was handled."""
        if key == "escape":
            if self._renaming_id is not None:
                self._end_rename()
            else:
                self._focus_command_input()
            return True
        if key == "f2" and self._renaming_id is None:
            self._begin_rename()
            return True
        if key == "ctrl+d" and self._renaming_id is None:
            self._request_delete()
            return True
        if key in ("up", "down") and self._renaming_id is None:
            self._pending_delete_id = None
            self._model.move(-1 if key == "up" else 1)
            self._update_selection_marks()
            self._scroll_to_selected()
            return True
        return False

    def _scroll_to_selected(self) -> None:
        selected = self._model.selected()
        if selected is None:
            return
        for card in self.query(SessionCardWidget):
            if card.session_id == selected.session_id:
                card.scroll_visible()
                return

    def _switch_selected(self) -> None:
        selected = self._model.selected()
        if selected is None or self._source is None:
            return
        self._pending_delete_id = None
        self.refresh_sessions(self._source.switch(selected.session_id))

    def _request_delete(self) -> None:
        selected = self._model.selected()
        if selected is None or self._source is None:
            return
        if self._model.is_current(selected):
            self._pending_delete_id = None
            self._set_message(CURRENT_DELETE_TEXT)
            return
        if self._pending_delete_id != selected.session_id:
            self._pending_delete_id = selected.session_id
            self._set_message(CONFIRM_DELETE_TEXT.format(name=selected.name))
            return
        self._pending_delete_id = None
        self.refresh_sessions(self._source.delete(selected.session_id))

    def _begin_rename(self) -> None:
        selected = self._model.selected()
        if selected is None:
            return
        self._pending_delete_id = None
        self._renaming_id = selected.session_id
        search = self.query_one(SEARCH_ID, Input)
        search.placeholder = RENAME_PLACEHOLDER
        search.value = selected.name
        search.focus()
        self._set_message(RENAME_HELP_TEXT)

    def _finish_rename(self, value: str) -> None:
        session_id = self._renaming_id
        new_name = value.strip()
        self._end_rename()
        if session_id is None or not new_name or self._source is None:
            return
        self.refresh_sessions(self._source.rename(session_id, new_name))

    def _end_rename(self) -> None:
        self._renaming_id = None
        search = self.query_one(SEARCH_ID, Input)
        search.placeholder = SEARCH_PLACEHOLDER
        search.value = self._model.query
        search.focus()
