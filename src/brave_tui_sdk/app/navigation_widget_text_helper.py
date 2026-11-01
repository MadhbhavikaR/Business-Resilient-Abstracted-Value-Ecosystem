"""Text helper utilities for navigation widget markup nodes."""

from __future__ import annotations

from brave_tui_sdk.parser.ui_node import UINode


class NavigationWidgetTextHelper:
    """Extracts display text from navigation markup nodes."""

    @staticmethod
    def text_content(node: UINode) -> str:
        """Return flattened textual children content for one markup node."""
        return "".join(part for part in node.children if isinstance(part, str)).strip()


text_content = NavigationWidgetTextHelper.text_content
