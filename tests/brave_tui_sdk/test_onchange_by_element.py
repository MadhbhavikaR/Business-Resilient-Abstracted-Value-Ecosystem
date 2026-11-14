"""Regression coverage for onchange dispatch on ol, accordion, and textarea."""

from __future__ import annotations

import asyncio
import json

from textual.widgets import TextArea

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.app.navigation_widgets import AccordionMarkupWidget, ListMarkupWidget
from brave_tui_sdk.events.ui_event import UIEvent


class _ChangeApp(BraveApp):
    markup = """
<div>
  <ol id="steps" onchange="steps.changed">
    <li>alpha</li>
    <li>beta</li>
  </ol>
  <accordion id="faq" onchange="faq.changed">
    <accordion-item id="q1" title="Question">Answer</accordion-item>
  </accordion>
  <textarea id="notes" onchange="notes.changed"></textarea>
</div>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


def _changes(app: _ChangeApp, name: str) -> list[UIEvent]:
    return [event for event in app.events if event.name == name]


def test_ordered_list_selection_dispatches_onchange() -> None:
    async def _scenario() -> None:
        app = _ChangeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            app.post_message(ListMarkupWidget.ItemSelected("steps", "step-1", "alpha"))
            await pilot.pause()

            changes = _changes(app, "steps.changed")
            assert len(changes) == 1
            assert changes[0].value == "alpha"

    asyncio.run(_scenario())


def test_accordion_expansion_dispatches_onchange_as_json() -> None:
    async def _scenario() -> None:
        app = _ChangeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            app.post_message(AccordionMarkupWidget.ItemExpanded("faq", "q1", "Question"))
            await pilot.pause()

            changes = _changes(app, "faq.changed")
            assert len(changes) == 1
            assert json.loads(str(changes[0].value)) == {"item_id": "q1", "title": "Question"}

    asyncio.run(_scenario())


def test_textarea_edit_dispatches_onchange() -> None:
    async def _scenario() -> None:
        app = _ChangeApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            app.query_one("#notes", TextArea).text = "draft"
            await pilot.pause()

            changes = _changes(app, "notes.changed")
            assert len(changes) >= 1
            assert changes[-1].value == "draft"

    asyncio.run(_scenario())
