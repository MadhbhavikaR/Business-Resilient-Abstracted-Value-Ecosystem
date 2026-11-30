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
    """Keeps the newest ``max_blocks`` blocks. Older blocks are dropped.

    Each block has its own expand state. The selected block is the one that
    ``toggle_selected`` expands or collapses. Without a selection, that is the newest block.
    """

    def __init__(self, max_blocks: int = MAX_BLOCKS) -> None:
        self._blocks: deque[BottomPanelBlock] = deque(maxlen=max_blocks)
        self._expanded: deque[bool] = deque(maxlen=max_blocks)
        self._selected: int | None = None

    def append(self, block: BottomPanelBlock) -> None:
        if len(self._blocks) == self._blocks.maxlen and self._selected is not None:
            # The oldest block drops off, so the selected index moves down by one.
            self._selected = self._selected - 1 if self._selected > 0 else None
        self._blocks.append(block)
        self._expanded.append(False)

    def replace_last(self, block: BottomPanelBlock) -> None:
        """Replace the newest block. Append when the transcript is empty."""
        if self._blocks:
            self._blocks[-1] = block
        else:
            self.append(block)

    def clear(self) -> None:
        self._blocks.clear()
        self._expanded.clear()
        self._selected = None

    def snapshot(self) -> list[dict[str, object]]:
        return [block.to_dict() for block in self._blocks]

    def restore(self, blocks: list[dict[str, object]]) -> None:
        """Replace all blocks with the saved ones. Keeps the newest ``max_blocks``."""
        self.clear()
        for data in blocks:
            self.append(BottomPanelBlock.from_dict(data))

    def select_and_toggle(self, index: int) -> bool:
        """Select the block at ``index`` and flip its expand state. Return the new state."""
        self._selected = index
        self._expanded[index] = not self._expanded[index]
        return self._expanded[index]

    def toggle_selected_index(self) -> int | None:
        """Flip the expand state of the selected block, or the newest block. Return its index."""
        if not self._blocks:
            return None
        index = len(self._blocks) - 1 if self._selected is None else self._selected
        self.select_and_toggle(index)
        return index

    def toggle_selected(self) -> bool:
        """Flip the expand state of the selected block, or the newest block. Return the new state."""
        index = self.toggle_selected_index()
        return False if index is None else self._expanded[index]

    @property
    def blocks(self) -> list[BottomPanelBlock]:
        return list(self._blocks)

    @property
    def is_empty(self) -> bool:
        return not self._blocks

    @property
    def is_full(self) -> bool:
        return len(self._blocks) == self._blocks.maxlen

    def entries(self) -> list[tuple[BottomPanelBlock, bool]]:
        """Return each block with its expand state, oldest first."""
        return list(zip(self._blocks, self._expanded, strict=True))

    def empty_text(self) -> RenderableType:
        return Text(EMPTY_TEXT, style=EMPTY_STYLE)
