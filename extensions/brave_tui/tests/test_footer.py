"""Tests for footer widget module."""

from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution
from brave_tui.tui_dashboard.footer.brave_tui_footer_widget import FooterWidget


class TestFooterWidget:
    """Verify footer state normalization and refresh behavior."""

    def test_set_message_trims_whitespace(self) -> None:
        footer = FooterWidget()

        footer.set_message("  ready  ")

        assert footer.message == "ready"

    def test_set_key_hints_falls_back_when_blank(self) -> None:
        footer = FooterWidget()

        footer.set_key_hints("   ")

        expected = (
            "/help for help | /extensions:list view installed extensions"
            "| /notifications view notifications | /logs view logs"
            "| ctrl+p: palette | /session:cancel close the page"
        )
        assert footer.key_hints == expected

    def test_rendered_text_updates_with_runtime_and_contributions(self) -> None:
        footer = FooterWidget()
        updates: list[str] = []
        footer.update = lambda text: updates.append(str(text))  # type: ignore[method-assign]

        footer.set_runtime_center("runtime:ok")
        footer.set_contributions([StatusContribution("ext-a", "left", "tenant:a", priority=3)])
        footer.set_icons(
            [
                FooterIconContribution(
                    extension_id="ext-a",
                    icon_id="ctx",
                    icon="🧠",
                    value="32k",
                    tooltip="Context",
                    active=True,
                    priority=3,
                )
            ]
        )

        assert updates
        assert "runtime:ok" in footer.rendered_text
        assert "tenant:a" in footer.rendered_text
