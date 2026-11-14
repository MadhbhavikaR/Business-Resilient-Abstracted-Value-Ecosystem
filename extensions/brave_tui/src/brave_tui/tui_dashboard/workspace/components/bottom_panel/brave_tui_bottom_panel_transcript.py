"""Bounded, append-only transcript of bottom panel blocks with a shared expand state."""

from __future__ import annotations

from collections import deque

from rich.console import RenderableType
from rich.text import Text

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)

EMPTY_TEXT = "No output yet."
EMPTY_STYLE = "dim"
MAX_BLOCKS = 100


class BottomPanelTranscript:
    """Keeps the newest ``max_blocks`` blocks. Older blocks are dropped."""

    def __init__(self, max_blocks: int = MAX_BLOCKS) -> None:
        self._blocks: deque[BottomPanelBlock] = deque(maxlen=max_blocks)
        self._expanded = False

    @property
    def expanded(self) -> bool:
        return self._expanded

    def append(self, block: BottomPanelBlock) -> None:
        self._blocks.append(block)

    def clear(self) -> None:
        self._blocks.clear()

    def snapshot(self) -> list[dict[str, object]]:
        return [block.to_dict() for block in self._blocks]

    def restore(self, blocks: list[dict[str, object]]) -> None:
        """Replace all blocks with the saved ones. Keeps the newest ``max_blocks``."""
        self._blocks.clear()
        for data in blocks:
            self._blocks.append(BottomPanelBlock.from_dict(data))

    def toggle_expanded(self) -> bool:
        self._expanded = not self._expanded
        return self._expanded

    def render(self) -> list[RenderableType]:
        if not self._blocks:
            return [Text(EMPTY_TEXT, style=EMPTY_STYLE)]
        return [block.render(self._expanded) for block in self._blocks]
