"""Tests for the embeddable BsmlWidget used by workspace bsml layout nodes."""

from __future__ import annotations

import asyncio
import json

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Input

from brave_tui_sdk.app.bsml_widget import BsmlWidget
from brave_tui_sdk.parser.markup_error import MarkupError

_MARKUP = """
<form id="profile" onsubmit="profile.submit" oninvalid="profile.invalid">
  <input id="nickname" name="nickname" required />
  <button id="go" type="submit">Go</button>
</form>
"""


class _HostApp(App[None]):
    def __init__(self, markup: str) -> None:
        super().__init__()
        self._markup = markup
        self.raised: list[BsmlWidget.EventRaised] = []

    def compose(self) -> ComposeResult:
        yield BsmlWidget(self._markup, widget_id="embedded")

    def on_bsml_widget_event_raised(self, message: BsmlWidget.EventRaised) -> None:
        self.raised.append(message)


def test_bsml_widget_validates_and_posts_events_to_host() -> None:
    async def _scenario() -> None:
        app = _HostApp(_MARKUP)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#go")
            await pilot.pause()

            invalid = [m.event for m in app.raised if m.event.name == "profile.invalid"]
            assert len(invalid) == 1
            assert json.loads(str(invalid[0].value))["errors"]["nickname"] == "required"

            app.query_one("#embedded").query_one("#nickname", Input).value = "pilot"
            # Textual drops a click while the button's active effect (0.2s) runs.
            await pilot.pause(0.3)
            await pilot.click("#go")
            await pilot.pause()

            submits = [m.event for m in app.raised if m.event.name == "profile.submit"]
            assert len(submits) == 1
            assert json.loads(str(submits[0].value)) == {"nickname": "pilot"}

    asyncio.run(_scenario())


def test_bsml_widget_rejects_invalid_markup() -> None:
    with pytest.raises(MarkupError):
        BsmlWidget('<form id="f"><input id="x" type="weird" /></form>')


_HEADINGS_MARKUP = "".join(f"<h{level}>Heading {level}</h{level}>" for level in range(1, 7))


def test_bsml_headings_render_with_framework_heading_styles() -> None:
    async def _scenario() -> None:
        app = _HostApp(_HEADINGS_MARKUP)
        async with app.run_test() as pilot:
            await pilot.pause()
            embedded = app.query_one("#embedded")
            for level in range(1, 7):
                heading = embedded.query_one(f".bsml-h{level}")
                assert str(heading.render()) == f"Heading {level}"
                assert heading.has_class("bsml-heading")
            h1_color = embedded.query_one(".bsml-h1").styles.color
            assert (h1_color.r, h1_color.g, h1_color.b) == (0xFF, 0xB3, 0xC6)

    asyncio.run(_scenario())
