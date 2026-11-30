"""Tests for breadcrumb segment selected message module."""

from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected


class TestBreadcrumbSegmentSelected:
    """Verify breadcrumb segment message behavior."""

    def test_preserves_constructor_values_and_coerces_index(self) -> None:
        message = BreadcrumbSegmentSelected(
            "crumb-id",
            "2",
            "Root",
            payload={"node": "root"},
            segments=("Home", "Root"),
        )

        assert message.breadcrumb_id == "crumb-id"
        assert message.index == 2
        assert message.label == "Root"
        assert message.payload == {"node": "root"}
        assert message.segments == ("Home", "Root")

    def test_normalizes_segments_sequence_to_tuple(self) -> None:
        message = BreadcrumbSegmentSelected(
            "crumb-id",
            1,
            "Child",
            payload=None,
            segments=["Home", "Child"],
        )

        assert message.segments == ("Home", "Child")

    def test_defaults_segments_to_empty_tuple(self) -> None:
        message = BreadcrumbSegmentSelected("crumb-id", 0, "Home")

        assert message.segments == ()
