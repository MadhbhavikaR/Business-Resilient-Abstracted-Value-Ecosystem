"""Markdown prompt editor: a multi-line TextArea opened from the command center.

Ctrl+S sends the text back to the command input. Escape cancels.
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Static, TextArea

from brave_tui_sdk.workspace_activity_panel import WorkspaceActivityPanel

HELP_TEXT = "ctrl+s: use text   escape: cancel"


def to_single_line(text: str) -> str:
    """Joins lines with a space. The command input is a single line."""
    return " ".join(part.strip() for part in text.splitlines() if part.strip())


class MarkdownEditorScreen(WorkspaceActivityPanel):
    """Edits a multi-line prompt. Dismisses with the text, or None when cancelled."""

    BINDINGS = [
        Binding("ctrl+s", "submit", "Use text", priority=True),
        Binding("escape", "cancel", "Cancel", priority=True),
    ]

    DEFAULT_CSS = """
    MarkdownEditorScreen {
        width: 100%;
        height: 100%;
    }
    MarkdownEditorScreen > #markdown-editor {
        width: 100%;
        height: 100%;
        border: round $accent;
        background: $surface;
        padding: 0 1;
    }
    MarkdownEditorScreen #markdown-editor-area {
        height: 1fr;
    }
    """

    can_focus = True

    def __init__(self, initial_text: str = "") -> None:
        super().__init__(id="markdown-editor-screen")
        self._initial_text = initial_text

    def compose(self) -> ComposeResult:
        with Vertical(id="markdown-editor"):
            yield TextArea(self._initial_text, id="markdown-editor-area", soft_wrap=True)
            yield Static(HELP_TEXT, id="markdown-editor-help")

    def on_mount(self) -> None:
        self.query_one("#markdown-editor-area", TextArea).focus()

    def action_submit(self) -> None:
        text = self.query_one("#markdown-editor-area", TextArea).text
        self.dismiss(to_single_line(text))

    def action_cancel(self) -> None:
        self.dismiss(None)
