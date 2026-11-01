"""Container widget that composes child nodes from the markup tree."""

from textual.app import ComposeResult
from textual.containers import Vertical

from brave_tui_sdk.parser.ui_node import UINode


class MarkupContainer(Vertical):
    """A Textual vertical container backed by one parsed markup node."""

    def __init__(self, node: UINode, app) -> None:
        super().__init__()
        self._node = node
        self._brave_app = app

    def compose(self) -> ComposeResult:
        for child in self._node.children:
            yield from self._brave_app._render_item(child)
