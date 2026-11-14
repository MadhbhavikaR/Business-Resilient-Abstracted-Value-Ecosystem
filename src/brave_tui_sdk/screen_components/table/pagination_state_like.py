"""Protocol for pagination state consumed by table screen helpers."""

from __future__ import annotations

from typing import Protocol


class PaginationStateLike(Protocol):
    """Protocol for pagination state consumed by table navigation helpers."""

    page_count: int
    previous_enabled: bool
    next_enabled: bool

    def label(self, include_total: bool = False) -> str:
        """Return a human-readable pagination label."""
