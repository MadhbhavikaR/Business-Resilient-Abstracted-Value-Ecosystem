"""Shared pagination state model for paged TUI screens."""

from __future__ import annotations


class PaginationState:
    """Represents page counters and previous/next availability."""

    def __init__(self, total_items: int, page_size: int, page_index: int) -> None:
        self._total_items = max(0, int(total_items))
        self._page_size = max(1, int(page_size))
        max_index = max(0, self.page_count - 1)
        self._page_index = max(0, min(int(page_index), max_index))

    @property
    def page_index(self) -> int:
        return self._page_index

    @property
    def page_count(self) -> int:
        if self._total_items <= 0:
            return 1
        return ((self._total_items - 1) // self._page_size) + 1

    @property
    def previous_enabled(self) -> bool:
        return self._page_index > 0

    @property
    def next_enabled(self) -> bool:
        return self._page_index + 1 < self.page_count

    def label(self, include_total: bool = False) -> str:
        base = (
            f"page {self._page_index + 1}/{self.page_count} "
            f"prev:{'enabled' if self.previous_enabled else 'disabled'} "
            f"next:{'enabled' if self.next_enabled else 'disabled'}"
        )
        if not include_total:
            return base
        return f"{base}, total:{self._total_items}"
