"""Stage-2 to Stage-5 SDK component contract coverage."""

from __future__ import annotations

import asyncio
import json

from brave_tui_sdk.app.editable_grid_widget import EditableGridWidget
from brave_tui_sdk.app.navigation_widgets import TabsMarkupWidget
from brave_tui_sdk.app.table_widget import TableWidget

from doubles.brave_tui_sdk.html_tag_app import HtmlTagApp
from doubles.brave_tui_sdk.stage245_app import Stage245App


def test_stage2_table_events_and_stage4_list_tabs_events() -> None:
    async def _scenario() -> None:
        app = Stage245App()
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#orders", TableWidget)
            table.post_message(TableWidget.RowSelected("orders", "o-2"))
            table.post_message(TableWidget.Sorted("orders", "qty", True))
            app.query_one("#items-list").focus()
            await pilot.press("down", "enter")
            tabs = app.query_one("#panes", TabsMarkupWidget)
            tabs.post_message(TabsMarkupWidget.TabChanged("panes", "tab-b", "B"))
            await pilot.pause()

            by_name = {event.name: event for event in app.events}
            assert json.loads(str(by_name["orders.row"].value)) == {"row_id": "o-2"}
            assert json.loads(str(by_name["orders.sort"].value)) == {
                "column_key": "qty",
                "reverse": True,
            }
            assert by_name["items.changed"].value == "beta"
            panes_events = [event for event in app.events if event.name == "panes.changed"]
            assert panes_events
            assert json.loads(str(panes_events[-1].value)) == {
                "label": "B",
                "tab_id": "tab-b",
            }

    asyncio.run(_scenario())


def test_html_native_table_and_list_contracts() -> None:
    async def _scenario() -> None:
        app = HtmlTagApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            table = app.query_one("#orders-html", TableWidget)
            table.post_message(TableWidget.RowSelected("orders-html", "h-2"))
            table.post_message(TableWidget.Sorted("orders-html", "qty", True))
            app.query_one("#items-html-list").focus()
            await pilot.press("down", "enter")
            await pilot.pause()

            by_name = {event.name: event for event in app.events}
            assert json.loads(str(by_name["orders_html.row"].value)) == {"row_id": "h-2"}
            assert json.loads(str(by_name["orders_html.sort"].value)) == {
                "column_key": "qty",
                "reverse": True,
            }
            assert by_name["items_html.changed"].value == "2. beta"

    asyncio.run(_scenario())


def test_stage3_editable_grid_commit_contract() -> None:
    async def _scenario() -> None:
        app = Stage245App()
        async with app.run_test() as pilot:
            await pilot.pause()
            grid = app.query_one("#grid", EditableGridWidget)
            grid._table.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert grid._editor.display is True
            grid._editor.value = "7"
            await pilot.press("enter")
            await pilot.pause()

            changed_events = [event for event in app.events if event.name == "grid.changed"]
            assert changed_events, "Expected grid.changed event after commit"
            payload = json.loads(str(changed_events[-1].value))
            assert payload["row_id"] == "r-1"
            assert payload["column_key"] == "name"
            assert payload["value"] == "7"

    asyncio.run(_scenario())
