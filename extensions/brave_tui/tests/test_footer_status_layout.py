"""Tests for footer status layout module."""

from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_dashboard.footer.brave_tui_footer_status_layout_service import FooterStatusLayout
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution


class TestFooterStatusLayout:
    """Verify deterministic footer layout behavior."""

    def test_compose_returns_three_lines(self) -> None:
        layout = FooterStatusLayout()

        rendered = layout.compose(
            message="ready",
            runtime_center="runtime:ok",
            key_hints="Tab:complete",
            contributions=[StatusContribution("ext-a", "left", "tenant:x", priority=1)],
            icons=[],
            width=60,
        )

        assert len(rendered.splitlines()) == 3

    def test_active_icon_tooltip_prefers_active_entry(self) -> None:
        layout = FooterStatusLayout()
        icons = [
            FooterIconContribution(
                extension_id="ext-a",
                icon_id="one",
                icon="A",
                value="1",
                tooltip="inactive tooltip",
                active=False,
                priority=1,
            ),
            FooterIconContribution(
                extension_id="ext-b",
                icon_id="two",
                icon="B",
                value="2",
                tooltip="active tooltip",
                active=True,
                priority=2,
            ),
        ]

        assert layout._active_icon_tooltip(icons) == "active tooltip"

    def test_join_tokens_trims_and_skips_empty_values(self) -> None:
        layout = FooterStatusLayout()

        joined = layout._join_tokens(["  alpha ", "", "  ", "beta"])

        assert joined == "alpha | beta"

    def test_fit_tokens_uses_budget_and_truncates_when_needed(self) -> None:
        layout = FooterStatusLayout()

        assert layout._fit_tokens(["short", "value"], budget=20) == "short | value"
        assert layout._fit_tokens(["very-long-token"], budget=6).endswith("...")
