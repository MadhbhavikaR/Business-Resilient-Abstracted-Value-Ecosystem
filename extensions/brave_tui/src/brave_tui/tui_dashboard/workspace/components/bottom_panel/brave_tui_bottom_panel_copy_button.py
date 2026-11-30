"""Clickable copy control shown above one output box."""

from __future__ import annotations

from textual import events
from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_clipboard import (
    write_system_clipboard,
)

COPY_LABEL = "⧉ copy"
COPIED_MESSAGE = "Copied the output box to the clipboard."
FALLBACK_MESSAGE = (
    "No system clipboard tool found. Copied through the terminal, which can cut off long output."
)
NO_OUTPUT_TO_COPY_MESSAGE = "There is no output box to copy."


class BottomPanelCopyButton(Static):
    """Copies the plain text of one output box to the clipboard when clicked."""

    def __init__(self, text: str) -> None:
        super().__init__(COPY_LABEL, classes="bottom-panel-copy")
        self._text = text

    def set_text(self, text: str) -> None:
        self._text = text

    def on_click(self, _event: events.Click) -> None:
        if write_system_clipboard(self._text):
            self.app.notify(COPIED_MESSAGE, timeout=2)
            return
        self.app.copy_to_clipboard(self._text)
        self.app.notify(FALLBACK_MESSAGE, severity="warning", timeout=6)
