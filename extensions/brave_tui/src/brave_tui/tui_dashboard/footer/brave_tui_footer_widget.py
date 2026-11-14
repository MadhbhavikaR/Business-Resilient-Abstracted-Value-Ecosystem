"""Footer widget for context and key-hint composition."""

from __future__ import annotations

from textual.events import Resize
from textual.widgets import Static

from brave_tui.tui_dashboard.footer.brave_tui_footer_status_layout_service import FooterStatusLayout
from brave_tui.tui_dashboard.footer.brave_tui_footer_text_service import FooterTextService
from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_dashboard.brave_tui_screen_asset_service import load_screen_css
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution


class FooterWidget(Static):
    """Displays runtime context and extension-owned status contributions."""

    DEFAULT_CSS = load_screen_css("footer/brave_tui_footer.tcss")

    def __init__(self) -> None:
        super().__init__(id="footer")
        self._message = ""
        self._runtime_center = ""
        self._text = FooterTextService()
        self._key_hints = self._text.default_key_hints()
        self._contributions: list[StatusContribution] = []
        self._icons: list[FooterIconContribution] = []
        self._layout = FooterStatusLayout()
        self._last_rendered_text = ""

    @property
    def message(self) -> str:
        return self._message

    @property
    def rendered_text(self) -> str:
        return self._last_rendered_text

    @property
    def key_hints(self) -> str:
        return self._key_hints

    def set_message(self, message: str) -> None:
        self._message = message.strip()
        self._refresh_text()

    def set_runtime_center(self, text: str) -> None:
        self._runtime_center = text.strip()
        self._refresh_text()

    def set_key_hints(self, text: str) -> None:
        self._key_hints = text.strip() or self._text.default_key_hints()
        self._refresh_text()

    def set_contributions(self, contributions: list[StatusContribution]) -> None:
        self._contributions = list(contributions)
        self._refresh_text()

    def set_icons(self, icons: list[FooterIconContribution]) -> None:
        self._icons = list(icons)
        self._refresh_text()

    def on_mount(self) -> None:
        self._refresh_text()

    def on_resize(self, _event: Resize) -> None:
        self._refresh_text()

    def _refresh_text(self) -> None:
        width = max(30, int(self.size.width or 80) - 2)
        line = self._layout.compose(
            message=self._message,
            runtime_center=self._runtime_center,
            key_hints=self._key_hints,
            contributions=self._contributions,
            icons=self._icons,
            width=width,
        )
        self._last_rendered_text = line
        self.update(line)
