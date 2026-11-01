"""Stage-2 to Stage-5 SDK component contract coverage."""

from __future__ import annotations

import asyncio
import json

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.app.editable_grid_widget import EditableGridWidget
from brave_tui_sdk.app.navigation_widgets import TabsMarkupWidget
from brave_tui_sdk.app.table_widget import TableWidget
from brave_tui_sdk.events.ui_event import UIEvent


class _Stage245App(BraveApp):
    markup = """
    <div>
      <table id="orders" on-row-select="orders.row" on-sort="orders.sort">
        <column key="id" label="ID" sortable />
        <column key="qty" label="Qty" format="int" sortable />
        <row id="o-1"><cell column="id">o-1</cell><cell column="qty">1</cell></row>
        <row id="o-2"><cell column="id">o-2</cell><cell column="qty">2</cell></row>
      </table>
      <data-grid id="grid" onchange="grid.changed">
        <column key="name" label="Name" />
        <column key="qty" label="Qty" format="int" />
        <row id="r-1"><cell column="name">apple</cell><cell column="qty">3</cell></row>
      </data-grid>
      <ul id="items" onchange="items.changed">
        <li>alpha</li>
        <li>beta</li>
      </ul>
      <tabs id="panes" onchange="panes.changed">
        <tab id="tab-a" label="A"><p>alpha</p></tab>
        <tab id="tab-b" label="B"><p>beta</p></tab>
      </tabs>
      <progress id="progress-1" total="10" value="4" />
      <spinner id="spinner-1" />
      <badge id="badge-1">ok</badge>
      <alert id="alert-1" severity="warn">Heads up</alert>
      <log-viewer id="logs"><line>line-1</line><line>line-2</line></log-viewer>
      <sparkline id="spark-1" data="[1,2,3,4]" />
    </div>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


class _HtmlTagApp(BraveApp):
    markup = """
    <div>
      <header>
        <h1>Catalog</h1>
        <p><strong>Overview</strong> <em>with emphasis</em></p>
      </header>
      <table id="orders-html" on-row-select="orders_html.row" on-sort="orders_html.sort">
        <thead>
          <tr>
            <th key="id">ID</th>
            <th key="qty">Qty</th>
          </tr>
        </thead>
        <tbody>
          <tr id="h-1">
            <td>h-1</td>
            <td>3</td>
          </tr>
          <tr id="h-2">
            <td>h-2</td>
            <td>4</td>
          </tr>
        </tbody>
      </table>
      <ol id="items-html" onchange="items_html.changed">
        <li>alpha</li>
        <li>beta</li>
      </ol>
    </div>
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[UIEvent] = []

    def handle_event(self, event: UIEvent) -> None:
        self.events.append(event)


def test_stage2_table_events_and_stage4_list_tabs_events() -> None:
    async def _scenario() -> None:
        app = _Stage245App()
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
        app = _HtmlTagApp()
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
        app = _Stage245App()
        async with app.run_test() as pilot:
            await pilot.pause()
            grid = app.query_one("#grid", EditableGridWidget)
            grid._table.focus()  # noqa: SLF001 - test-only assertion surface
            await pilot.press("enter")
            await pilot.pause()
            assert grid._editor.display is True  # noqa: SLF001 - test-only assertion surface
            grid._editor.value = "7"  # noqa: SLF001 - test-only assertion surface
            await pilot.press("enter")
            await pilot.pause()

            changed_events = [event for event in app.events if event.name == "grid.changed"]
            assert changed_events, "Expected grid.changed event after commit"
            payload = json.loads(str(changed_events[-1].value))
            assert payload["row_id"] == "r-1"
            assert payload["column_key"] == "name"
            assert payload["value"] == "7"

    asyncio.run(_scenario())
