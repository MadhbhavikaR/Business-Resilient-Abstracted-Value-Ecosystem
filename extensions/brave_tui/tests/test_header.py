"""Tests for header widget module."""

from brave_tui.tui_dashboard.header.brave_tui_header_widget import HeaderWidget


class TestHeaderWidget:
    """Verify header unread and rendered text behavior."""

    def test_set_unread_clamps_negative_values_to_zero(self) -> None:
        header = HeaderWidget()

        header.set_unread(-5)

        assert header.unread == 0

    def test_refresh_text_renders_unread_badge_and_subtitle(self) -> None:
        header = HeaderWidget()
        updated: list[str] = []
        header.update = lambda text: updated.append(str(text))  # type: ignore[method-assign]

        header.set_unread(7)

        assert updated
        rendered = updated[-1]
        assert "🔔 7" in rendered
        assert "Business Resilient Abstracted Value Ecosystem" in rendered
