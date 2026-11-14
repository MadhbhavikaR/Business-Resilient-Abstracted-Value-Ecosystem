from __future__ import annotations

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.events.ui_event import UIEvent


class Stage245App(BraveApp):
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
