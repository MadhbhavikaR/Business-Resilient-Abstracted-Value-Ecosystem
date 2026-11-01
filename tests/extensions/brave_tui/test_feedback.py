"""Tests for shared feedback helper module."""

from tui_components.feedback import StaticTextFeedbackUpdater


class _StaticStub:
    def __init__(self) -> None:
        self.updated: list[str] = []

    def update(self, value: str) -> None:
        self.updated.append(value)


class _OwnerStub:
    def __init__(self, target) -> None:
        self.target = target
        self.queries: list[str] = []

    def query_one(self, selector, _type):
        self.queries.append(selector)
        return self.target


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
