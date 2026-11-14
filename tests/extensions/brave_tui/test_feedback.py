"""Tests for shared feedback helper module."""

from brave_tui_sdk.screen_components.form_field.form_field_feedback_service import (
    StaticTextFeedbackUpdater,
)
from doubles.extensions.brave_tui.owner_stub import _OwnerStub
from doubles.extensions.brave_tui.test_feedback.static_stub import _StaticStub


class TestStaticTextFeedbackUpdater:
    """Verify static text update helper contract."""

    def test_update_static_text_queries_expected_selector(self) -> None:
        widget = _StaticStub()
        owner = _OwnerStub(widget)

        StaticTextFeedbackUpdater.update_static_text(owner, "message", "ready")

        assert owner.queries == ["#message"]
        assert widget.updated == ["ready"]

    def test_update_static_text_coerces_non_string_values(self) -> None:
        widget = _StaticStub()
        owner = _OwnerStub(widget)

        StaticTextFeedbackUpdater.update_static_text(owner, "count", 42)  # type: ignore[arg-type]

        assert widget.updated == ["42"]
