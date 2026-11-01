"""Tests for shared pagination navigation helper module."""

from tui_components.navigation import (
    PaginationNavigation,
    clamp_page_index,
    next_page_index,
    pagination_label,
    previous_page_index,
)
from tui_models.pagination_state import PaginationState


class TestPaginationNavigation:
    """Verify deterministic pagination navigation behavior."""

    def test_clamp_page_index_respects_bounds(self) -> None:
        state = PaginationState(total_items=25, page_size=10, page_index=0)

        assert PaginationNavigation.clamp_page_index(-9, state) == 0
        assert PaginationNavigation.clamp_page_index(99, state) == 2
        assert clamp_page_index(1.9, state) == 1

    def test_next_page_index_changes_only_when_enabled(self) -> None:
        blocked_state = PaginationState(total_items=21, page_size=10, page_index=2)
        enabled_state = PaginationState(total_items=21, page_size=10, page_index=1)

        assert PaginationNavigation.next_page_index(2, blocked_state) == 2
        assert next_page_index(1, enabled_state) == 2

    def test_previous_page_index_changes_only_when_enabled(self) -> None:
        blocked_state = PaginationState(total_items=21, page_size=10, page_index=0)
        enabled_state = PaginationState(total_items=21, page_size=10, page_index=1)

        assert PaginationNavigation.previous_page_index(0, blocked_state) == 0
        assert previous_page_index(1, enabled_state) == 0

    def test_pagination_label_matches_state_label_with_total(self) -> None:
        state = PaginationState(total_items=21, page_size=10, page_index=1)

        assert pagination_label(state) == "page 2/3 prev:enabled next:enabled, total:21"
