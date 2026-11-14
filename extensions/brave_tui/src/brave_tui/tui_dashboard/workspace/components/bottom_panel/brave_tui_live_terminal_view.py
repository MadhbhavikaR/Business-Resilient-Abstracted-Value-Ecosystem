"""Widget that draws a live terminal session and sends the user's keys to it."""

from __future__ import annotations

from collections.abc import Callable

from textual.events import Key, Paste, Resize
from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_session import (
    LiveTerminalSession,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_terminal_key_encoder import (
    encode_key,
)

LIVE_VIEW_ID = "workspace-live-terminal"
EXIT_KEY = "ctrl+q"
REFRESH_SECONDS = 0.05


class LiveTerminalView(Static, can_focus=True):
    """Shows the screen of a live session. Keys go to the program until ``ctrl+q``.

    The view ends when the program exits or the user presses ``ctrl+q``. It then calls
    ``on_finish`` once. The caller owns the session and must stop it.
    """

    def __init__(self, session: LiveTerminalSession, on_finish: Callable[[], None]) -> None:
        super().__init__("", id=LIVE_VIEW_ID)
        self._session = session
        self._on_finish = on_finish
        self._finished = False
        self._drawn_version: int | None = None

    def on_mount(self) -> None:
        self._sync_size()
        self.set_interval(REFRESH_SECONDS, self._tick)
        self.focus()
        self._tick()

    def on_resize(self, _event: Resize) -> None:
        self._sync_size()

    def on_key(self, event: Key) -> None:
        event.prevent_default()
        event.stop()
        if event.key == EXIT_KEY:
            self.finish()
            return
        data = encode_key(event.key, event.character)
        if data is not None:
            self._session.write(data)

    def on_paste(self, event: Paste) -> None:
        event.prevent_default()
        event.stop()
        self._session.write(event.text.encode("utf-8"))

    def on_blur(self) -> None:
        if not self._finished:
            self.call_after_refresh(self.focus)

    def finish(self) -> None:
        if self._finished:
            return
        self._finished = True
        self._on_finish()

    def _tick(self) -> None:
        if self._finished:
            return
        if not self._session.is_running:
            self.finish()
            return
        version = self._session.version
        if version == self._drawn_version:
            return
        self._drawn_version = version
        self.update(self._session.snapshot())

    def _sync_size(self) -> None:
        width, height = self.content_size
        if width > 0 and height > 0:
            self._session.resize(height, width)
