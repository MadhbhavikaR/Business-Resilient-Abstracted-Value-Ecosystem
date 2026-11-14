from __future__ import annotations

from collections.abc import Callable
from typing import Any

from textual.app import App, ComposeResult

from brave_tui_sdk.app.bsml_widget import BsmlWidget


class InteractiveHost(App[None]):
    def __init__(self, markup: str, handler_factory: Callable[[App[None]], Any]) -> None:
        super().__init__()
        self._markup = markup
        self._handler_factory = handler_factory

    def compose(self) -> ComposeResult:
        widget = BsmlWidget(self._markup, widget_id="embedded")
        widget.event_handlers = self._handler_factory(self).handlers()
        yield widget
