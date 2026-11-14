"""Regression coverage for tree-view selection dispatch."""

from __future__ import annotations

import asyncio

from textual.widgets import Tree

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.app.navigation_widgets import TreeMarkupWidget
from brave_tui_sdk.events.ui_event import UIEvent


class _TreeSelectionApp(BraveApp):
    markup = """
<tree-view id="explorer" label="Root" onchange="explorer.changed">
  <tree-item id="node-alpha" label="Alpha" />
</tree-view>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


def test_tree_selection_dispatches_selected_label_without_attribute_error() -> None:
    async def _scenario() -> None:
        app = _TreeSelectionApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            tree = app.query_one(Tree)
            alpha = tree.root.children[0]
            tree.post_message(Tree.NodeSelected(alpha))
            await pilot.pause()

            changes = [event for event in app.events if event.name == "explorer.changed"]
            assert len(changes) == 1
            assert changes[0].value == "Alpha"

    asyncio.run(_scenario())


def test_tree_markup_item_selected_dispatches_label_without_attribute_error() -> None:
    async def _scenario() -> None:
        app = _TreeSelectionApp()
        async with app.run_test() as pilot:
            await pilot.pause()

            app.post_message(TreeMarkupWidget.ItemSelected("explorer", "node-alpha", "Alpha"))
            await pilot.pause()

            changes = [event for event in app.events if event.name == "explorer.changed"]
            assert len(changes) == 1
            assert changes[0].value == "Alpha"

    asyncio.run(_scenario())
