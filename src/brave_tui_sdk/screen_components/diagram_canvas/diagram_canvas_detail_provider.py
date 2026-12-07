"""Extension-safe protocol for resolving selected canvas items."""

from __future__ import annotations

from typing import Protocol

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail import DiagramCanvasDetail


class DiagramCanvasDetailProvider(Protocol):
    """Resolve a selected semantic item into a child diagram or structured details."""

    def resolve(self, context_id: str, item_id: str, label: str) -> DiagramCanvasDetail | None:
        """Return the registered detail, or None when the item has no child."""
