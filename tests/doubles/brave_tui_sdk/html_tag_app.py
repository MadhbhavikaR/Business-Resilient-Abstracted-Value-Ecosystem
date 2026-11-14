from __future__ import annotations

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.events.ui_event import UIEvent


class HtmlTagApp(BraveApp):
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
