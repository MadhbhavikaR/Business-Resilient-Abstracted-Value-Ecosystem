"""Tests for pagination state model module."""

from tui_models.pagination_state import PaginationState


class TestPaginationState:
    """Verify pagination state behavior."""

    def test_clamps_constructor_values_and_page_count_minimum(self) -> None:
        state = PaginationState(total_items=-5, page_size=0, page_index=-7)

        assert state.page_index == 0
        assert state.page_count == 1
        assert state.previous_enabled is False
        assert state.next_enabled is False

    def test_computes_navigation_flags_for_middle_page(self) -> None:
        state = PaginationState(total_items=25, page_size=10, page_index=1)

        assert state.page_count == 3
        assert state.page_index == 1
        assert state.previous_enabled is True
        assert state.next_enabled is True

    def test_clamps_page_index_to_last_page(self) -> None:
        state = PaginationState(total_items=21, page_size=10, page_index=99)

        assert state.page_count == 3
        assert state.page_index == 2
        assert state.previous_enabled is True
        assert state.next_enabled is False

    def test_label_formats_with_and_without_totals(self) -> None:
        state = PaginationState(total_items=21, page_size=10, page_index=2)

        assert state.label() == "page 3/3 prev:enabled next:disabled"
        assert state.label(include_total=True) == (
            "page 3/3 prev:enabled next:disabled, total:21"
        )
