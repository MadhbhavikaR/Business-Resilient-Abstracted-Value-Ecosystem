"""Grid container widget backed by a markup node."""

from textual.app import ComposeResult
from textual.containers import Grid

from brave_tui_sdk.parser.ui_node import UINode


class GridMarkupContainer(Grid):
    """Render children in a native Textual grid layout."""

    def __init__(self, node: UINode, app) -> None:
        super().__init__()
        self._node = node
        self._brave_app = app

    def compose(self) -> ComposeResult:
        for child in self._node.children:
            yield from self._brave_app._render_item(child)
