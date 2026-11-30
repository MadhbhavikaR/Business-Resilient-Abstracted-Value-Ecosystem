"""Fake TUI runtime that records popup and panel calls for brave-proxy tests."""

from __future__ import annotations


class FakeTuiRuntime:
    def __init__(self, popup_error: Exception | None = None) -> None:
        self._popup_error = popup_error
        self.popups: list[dict[str, object]] = []
        self.panels: list[tuple[str, str]] = []

    def open_input_form_popup(self, schema, on_done, validator=None) -> None:
        if self._popup_error is not None:
            raise self._popup_error
        self.popups.append({"schema": schema, "on_done": on_done})

    def show_bottom_panel(self, title: str, text: str) -> None:
        self.panels.append((title, text))
