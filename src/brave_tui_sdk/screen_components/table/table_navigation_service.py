"""Shared pagination/navigation helpers for table-backed screens."""

from __future__ import annotations

from brave_tui_sdk.screen_components.table.pagination_state_like import PaginationStateLike


class PaginationNavigation:
    """Computes navigation state for paginated table screens."""

    @staticmethod
    def clamp_page_index(page_index: int, state: PaginationStateLike) -> int:
        """Clamp a page index to the valid range for the pagination state.

        Args:
            page_index: Requested zero-based page index. It is converted to
                ``int`` before use.
            state: Pagination state that provides the page count.

        Returns:
            The page index, limited to the range from 0 to ``page_count - 1``.

        """
        return max(
            0,
            min(
                PaginationNavigation._coerced_page_index(page_index),
                PaginationNavigation._max_page_index(state),
            ),
        )

    @staticmethod
    def next_page_index(page_index: int, state: PaginationStateLike) -> int:
        """Return the index of the next page when navigation is enabled.

        Args:
            page_index: Current zero-based page index.
            state: Pagination state that reports whether next navigation is
                enabled.

        Returns:
            ``page_index + 1`` when next navigation is enabled, otherwise the
            current index.

        """
        return PaginationNavigation._page_index_with_offset(
            page_index=page_index,
            offset=1,
            enabled=state.next_enabled,
        )

    @staticmethod
    def previous_page_index(page_index: int, state: PaginationStateLike) -> int:
        """Return the index of the previous page when navigation is enabled.

        Args:
            page_index: Current zero-based page index.
            state: Pagination state that reports whether previous navigation
                is enabled.

        Returns:
            ``page_index - 1`` when previous navigation is enabled, otherwise
            the current index.

        """
        return PaginationNavigation._page_index_with_offset(
            page_index=page_index,
            offset=-1,
            enabled=state.previous_enabled,
        )

    @staticmethod
    def pagination_label(state: PaginationStateLike) -> str:
        """Return the pagination label that includes the total page count.

        Args:
            state: Pagination state that renders the label.

        Returns:
            Human-readable pagination text.

        """
        return state.label(include_total=True)

    @staticmethod
    def _coerced_page_index(page_index: int) -> int:
        return int(page_index)

    @staticmethod
    def _max_page_index(state: PaginationStateLike) -> int:
        return max(0, state.page_count - 1)

    @staticmethod
    def _page_index_with_offset(page_index: int, offset: int, enabled: bool) -> int:
        normalized_index = PaginationNavigation._coerced_page_index(page_index)
        if not enabled:
            return normalized_index
        return normalized_index + offset
