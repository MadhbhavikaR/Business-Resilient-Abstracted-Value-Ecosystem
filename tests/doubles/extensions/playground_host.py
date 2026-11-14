from __future__ import annotations

from textual.app import App, ComposeResult

from brave_tui_sdk.app.bsml_widget import BsmlWidget


class PlaygroundHost(App[None]):
    def __init__(self, markup: str) -> None:
        super().__init__()
        self._markup = markup

    def compose(self) -> ComposeResult:
        yield BsmlWidget(self._markup, widget_id="playground")
