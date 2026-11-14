"""Header widget for the BRAVE TUI shell."""

from __future__ import annotations

from textual.events import Click, Resize
from textual.message import Message
from textual.widgets import Static

from brave_tui.tui_dashboard.header.brave_tui_header_text_service import HeaderTextService
from brave_tui.tui_dashboard.brave_tui_screen_asset_service import load_screen_css
from brave_tui.tui_dashboard.brave_tui_text_layout_service import compose_triplet


class HeaderWidget(Static):
    """Displays BRAVE branding and notification state."""

    DEFAULT_CSS = load_screen_css("header/brave_tui_header.tcss")

    class UnreadClicked(Message):
        """Sent when user clicks unread badge in the header."""

        def __init__(self, unread: int) -> None:
            super().__init__()
            self.unread = unread

    def __init__(self) -> None:
        super().__init__(id="header")
        self._unread = 0
        self._text = HeaderTextService()

    @property
    def unread(self) -> int:
        return self._unread

    def set_unread(self, unread: int) -> None:
        self._unread = max(0, int(unread))
        self._refresh_text()

    def on_mount(self) -> None:
        self._refresh_text()

    def on_resize(self, _event: Resize) -> None:
        self._refresh_text()

    def on_click(self, event: Click) -> None:
        self.post_message(self.UnreadClicked(self._unread))
        event.stop()

    def _refresh_text(self) -> None:
        width = max(24, int(self.size.width or 80) - 2)
        line1 = compose_triplet(
            left=self._text.brand(),
            center="",
            right=f"{self._text.notification_prefix()} {self._unread}",
            width=width,
        )
        line2 = compose_triplet(
            left=self._text.subtitle(),
            center="",
            right="",
            width=width,
        )
        self.update(f"{line1}\n{line2}")
