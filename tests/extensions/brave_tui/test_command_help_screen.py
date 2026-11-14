"""Tests for command help screen module."""

from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected
from brave_tui.tui_dashboard.workspace.components.help.brave_tui_help_screen import CommandHelpScreen
from doubles.extensions.brave_tui.breadcrumb_stub import _BreadcrumbStub
from doubles.extensions.brave_tui.markdown_stub import _MarkdownStub
from doubles.extensions.brave_tui.nav_state_stub import _NavStateStub
from doubles.extensions.brave_tui.test_command_help_screen.input_stub import _InputStub
from doubles.extensions.brave_tui.test_command_help_screen.static_stub import _StaticStub


class TestCommandHelpScreen:
    """Verify command help popup helper behavior."""

    def test_extract_title_returns_h1_or_empty(self) -> None:
        screen = CommandHelpScreen("Help", "# Intro\nbody")

        assert screen._extract_title("# Intro\ntext") == "Intro"
        assert screen._extract_title("no heading") == ""

    def test_bsml_defaults_and_overrides_drive_key_configuration(self) -> None:
        screen = CommandHelpScreen("Help", "Body")
        assert screen._dismiss_key == "escape"
        assert "backspace" in screen._back_keys

        overridden = CommandHelpScreen(
            "Help",
            "Body",
            config_overrides={
                "data-key-dismiss": "x",
                "data-back-keys": "left,ctrl+b",
            },
        )
        assert overridden._dismiss_key == "x"
        assert overridden._back_keys == {"left", "ctrl+b"}

    def test_apply_payload_updates_title_body_and_clears_search(self) -> None:
        screen = CommandHelpScreen("Help", "Initial body")
        title = _StaticStub()
        search = _InputStub()
        body = _MarkdownStub()
        breadcrumb = _BreadcrumbStub()
        widgets = {
            "#help-popup-title": title,
            "#help-popup-search": search,
            "#help-popup-body": body,
            "#help-popup-breadcrumb": breadcrumb,
        }
        screen.query_one = lambda selector, *_: widgets[selector]  # type: ignore[method-assign]

        screen._apply_payload(("New title", "New body"))

        assert title.updated[-1] == "New title"
        assert search.value == ""
        assert screen.body_text == "New body"
        assert body.updated[-1] == "New body"

    def test_render_body_filters_and_uses_no_match_fallback(self, monkeypatch) -> None:
        screen = CommandHelpScreen("Help", "alpha\nbeta\nGamma")
        body = _MarkdownStub()
        screen.query_one = lambda selector, *_: body if selector == "#help-popup-body" else None  # type: ignore[method-assign]
        monkeypatch.setattr(
            "brave_tui.tui_dashboard.workspace.components.help.brave_tui_help_screen.screen_format",
            lambda *_args, **kwargs: f"No matches for '{kwargs['query']}'.",
        )

        screen._render_body("ga")
        assert screen.body_text == "Gamma"
        assert body.updated[-1] == "Gamma"

        screen._render_body("zzz")
        assert screen.body_text == "No matches for 'zzz'."
        assert body.updated[-1] == "No matches for 'zzz'."

    def test_back_and_breadcrumb_selection_route_payloads(self) -> None:
        screen = CommandHelpScreen("Help", "Body")
        nav_state = _NavStateStub()
        breadcrumb = _BreadcrumbStub()
        screen._nav_state = nav_state

        def query_one(selector: str, *_args):
            if selector == "#help-popup-breadcrumb":
                return breadcrumb
            return None

        screen.query_one = query_one  # type: ignore[method-assign]
        applied: list[tuple[str, str] | None] = []
        screen._apply_payload = lambda payload: applied.append(payload)  # type: ignore[method-assign]

        screen._navigate_back()
        assert applied[-1] == ("Back title", "Back body")
        assert breadcrumb.synced is True

        event = BreadcrumbSegmentSelected(
            "help-popup-breadcrumb",
            1,
            "Current",
            payload=("Direct title", "Direct body"),
            segments=("Help", "Current"),
        )
        screen.on_breadcrumb_segment_selected(event)
        assert applied[-1] == ("Direct title", "Direct body")
