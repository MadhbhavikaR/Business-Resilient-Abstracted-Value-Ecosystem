"""Shared pagination/navigation helpers for table-backed screens."""

from __future__ import annotations

from tui_models.pagination_state import PaginationState


class PaginationNavigation:
    """Computes navigation state for paginated table screens."""

    @staticmethod
    def clamp_page_index(page_index: int, state: PaginationState) -> int:
        """Clamp page index to valid range for the current pagination state."""
        return max(
            0,
            min(
                PaginationNavigation._coerced_page_index(page_index),
                PaginationNavigation._max_page_index(state),
            ),
        )

    @staticmethod
    def next_page_index(page_index: int, state: PaginationState) -> int:
        """Advance one page when possible, otherwise return the existing index."""
        return PaginationNavigation._page_index_with_offset(
            page_index=page_index,
            offset=1,
            enabled=state.next_enabled,
        )

    @staticmethod
    def previous_page_index(page_index: int, state: PaginationState) -> int:
        """Move one page backward when possible, otherwise return existing index."""
        return PaginationNavigation._page_index_with_offset(
            page_index=page_index,
            offset=-1,
            enabled=state.previous_enabled,
        )

    @staticmethod
    def pagination_label(state: PaginationState) -> str:
        """Render consistent pagination footer text."""
        return state.label(include_total=True)

    @staticmethod
    def _coerced_page_index(page_index: int) -> int:
        return int(page_index)

    @staticmethod
    def _max_page_index(state: PaginationState) -> int:
        return max(0, state.page_count - 1)

    @staticmethod
    def _page_index_with_offset(page_index: int, offset: int, enabled: bool) -> int:
        normalized_index = PaginationNavigation._coerced_page_index(page_index)
        if not enabled:
            return normalized_index
        return normalized_index + offset


clamp_page_index = PaginationNavigation.clamp_page_index
next_page_index = PaginationNavigation.next_page_index
previous_page_index = PaginationNavigation.previous_page_index
pagination_label = PaginationNavigation.pagination_label
