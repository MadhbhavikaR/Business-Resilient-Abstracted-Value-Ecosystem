"""Tests for breadcrumb widget module."""

from __future__ import annotations

import pytest
from brave_tui_sdk.breadcrumb_state import BreadcrumbState

from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb


class TestBreadcrumb:
    """Verify breadcrumb widget deterministic behavior."""

    def test_rejects_segments_and_state_together(self) -> None:
        state = BreadcrumbState("Help")

        with pytest.raises(ValueError, match="Provide either segments or state, not both."):
            Breadcrumb("Help", state=state)

    def test_set_segments_strips_blanks_and_clears_bound_state(self) -> None:
        state = BreadcrumbState("Help", "Root")
        crumb = Breadcrumb(state=state)
        assert crumb.segments == ("Help", "Root")

        crumb.set_segments("  Alpha ", " ", "", " Beta ")

        assert crumb.segments == ("Alpha", "Beta")
        assert crumb._state is None
        assert crumb._segment_bounds == [(0, 5), (8, 12)]

    def test_compute_segment_bounds_tracks_separator_offsets(self) -> None:
        crumb = Breadcrumb()

        bounds = crumb._compute_segment_bounds(("Home", "Settings", "Profile"))

        assert bounds == [(0, 4), (7, 15), (18, 25)]

    def test_segment_index_for_x_handles_in_range_and_out_of_range(self) -> None:
        crumb = Breadcrumb("Home", "Settings")

        assert crumb._segment_index_for_x(0) == 0
        assert crumb._segment_index_for_x(3) == 0
        assert crumb._segment_index_for_x(4) is None
        assert crumb._segment_index_for_x(7) == 1
        assert crumb._segment_index_for_x(14) == 1
        assert crumb._segment_index_for_x(15) is None
