"""One session card in the sessions sidebar."""

from __future__ import annotations

from pathlib import PurePath

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import Click
from textual.message import Message
from textual.widgets import Static

from brave.core.session.session_record import SessionRecord

DELETE_GLYPH = "X"
SELECTED_CLASS = "-selected"
CURRENT_CLASS = "-current"


class SessionCardWidget(Horizontal):
    """Shows name, id, and folder. A click on the body switches. A click on X deletes."""

    DEFAULT_CSS = """
    SessionCardWidget {
        height: auto;
        padding: 0 1;
        margin: 0 0 1 0;
        border: round $panel;
    }
    SessionCardWidget.-selected {
        border: round #6fc7ff;
    }
    SessionCardWidget.-current .session-card-name {
        color: #7bd88f;
    }
    SessionCardWidget > .session-card-body {
        width: 1fr;
        height: auto;
    }
    SessionCardWidget > .session-card-side {
        width: 3;
        height: auto;
        color: $text-muted;
    }
    SessionCardWidget > .session-card-side:hover {
        color: #ff6b6b;
    }
    SessionCardWidget .session-card-badge {
        display: none;
    }
    """

    class Selected(Message):
        def __init__(self, session_id: str) -> None:
            super().__init__()
            self.session_id = session_id

    class DeleteRequested(Message):
        def __init__(self, session_id: str) -> None:
            super().__init__()
            self.session_id = session_id

    def __init__(self, record: SessionRecord, is_current: bool, is_selected: bool) -> None:
        classes = []
        if is_current:
            classes.append(CURRENT_CLASS)
        if is_selected:
            classes.append(SELECTED_CLASS)
        super().__init__(classes=" ".join(classes))
        self.session_id = record.session_id
        self._record = record
        self._delete_button = Static(DELETE_GLYPH, classes="session-card-side")
        self._body = Static(self._body_text(record, is_current), classes="session-card-body")

    def compose(self) -> ComposeResult:
        # Placeholder slot for a status badge (alert, done, processing). Hidden until built.
        yield Static("", classes="session-card-badge")
        yield self._body
        yield self._delete_button

    def on_click(self, event: Click) -> None:
        event.stop()
        if event.widget is self._delete_button:
            self.post_message(self.DeleteRequested(self.session_id))
        else:
            self.post_message(self.Selected(self.session_id))

    @staticmethod
    def _body_text(record: SessionRecord, is_current: bool) -> Text:
        marker = "* " if is_current else ""
        folder = PurePath(record.cwd).name or record.cwd or "-"
        body = Text()
        body.append(f"{marker}{record.name}\n", style="bold")
        body.append(f"id: {record.session_id}\n", style="dim")
        body.append(f"location: {folder}", style="dim")
        return body
