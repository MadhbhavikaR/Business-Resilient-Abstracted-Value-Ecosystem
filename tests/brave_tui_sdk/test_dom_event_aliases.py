"""DOM-style BSML event alias contract coverage."""

from __future__ import annotations

import asyncio
import json

from textual import events
from textual.widget import Widget
from textual.widgets import Input

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.events.ui_event import UIEvent


class _DomAliasApp(BraveApp):
    markup = """
    <form id="profile-form" onsubmit="profile.submit">
      <div
        id="panel"
        onload="panel.load"
        onclick="panel.click"
        ondblclick="panel.dblclick"
        onmouseover="panel.over"
        onmouseout="panel.out"
        onmouseenter="panel.enter"
        onmouseleave="panel.leave"
        onscroll="panel.scroll"
        tooltip="Panel tooltip"
      >
        <input
          id="nickname"
          name="nickname"
          onfocus="nick.focus"
          oninput="nick.input"
          onchange="nick.change"
          onkeydown="nick.keydown"
          onkeyup="nick.keyup"
        />
      </div>
      <button id="submit-profile" type="submit">Submit</button>
    </form>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


def test_dom_style_aliases_emit_events_with_tooltip_payload() -> None:
    async def _scenario() -> None:
        app = _DomAliasApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            assert any(event.name == "panel.load" for event in app.events)

            nickname = app.query_one("#nickname", Input)
            nickname.post_message(events.Focus())
            nickname.value = "captain"
            await pilot.click("#nickname")
            app.post_message(events.Key("x", "x"))

            panel = app.query_one("#panel", Widget)
            panel.post_message(events.Enter(panel))
            panel.post_message(events.Click(panel, 1, 2, 0, 0, 1, False, False, False, chain=1))
            panel.post_message(events.Click(panel, 1, 2, 0, 0, 1, False, False, False, chain=2))
            panel.post_message(events.MouseScrollDown(panel, 0, 0, 0, -1, 0, False, False, False))
            panel.post_message(events.Leave(panel))

            await pilot.click("#submit-profile")
            await pilot.pause()

            names = {event.name for event in app.events}
            assert "nick.focus" in names
            assert "nick.input" in names
            assert "nick.change" in names
            assert "nick.keydown" in names
            assert "nick.keyup" in names
            assert "panel.click" in names
            assert "panel.dblclick" in names
            assert "panel.enter" in names
            assert "panel.leave" in names
            assert "panel.over" in names
            assert "panel.out" in names
            assert "panel.scroll" in names
            assert "profile.submit" in names

            over_events = [event for event in app.events if event.name == "panel.over"]
            assert over_events
            payload = json.loads(str(over_events[-1].value))
            assert payload["tooltip"] == "Panel tooltip"

    asyncio.run(_scenario())
