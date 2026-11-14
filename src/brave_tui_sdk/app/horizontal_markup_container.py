"""Horizontal container widget backed by a markup node."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.containers import Horizontal

from brave_tui_sdk.parser.ui_node import UINode

if TYPE_CHECKING:
    from brave_tui_sdk.app.brave_app import BraveApp


class HorizontalMarkupContainer(Horizontal):
    """Render children in a native Textual horizontal layout."""

    def __init__(self, node: UINode, app: BraveApp) -> None:
        """Store the markup node and the app that renders its children.

        Args:
            node: The parsed markup node whose children this container renders.
            app: The app whose ``render_item`` method renders each child.

        """
        super().__init__()
        self._node = node
        self._brave_app = app

    def compose(self) -> ComposeResult:
        """Yield the widgets rendered from each child markup node."""
        for child in self._node.children:
            yield from self._brave_app.render_item(child)
