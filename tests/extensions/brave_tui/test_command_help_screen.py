"""Tests for command help screen module."""

from tui_breadcrumbs.breadcrumb_segment_selected import BreadcrumbSegmentSelected
from tui_shell.command_help_screen import CommandHelpScreen


class _StaticStub:
    def __init__(self) -> None:
        self.updated: list[str] = []

    def update(self, value: str) -> None:
        self.updated.append(value)


class _InputStub:
    def __init__(self) -> None:
        self.value = "non-empty"


class _MarkdownStub:
    def __init__(self) -> None:
        self.updated: list[str] = []

    def update(self, value: str) -> None:
        self.updated.append(value)


class _BreadcrumbStub:
    def __init__(self) -> None:
        self.synced = False

    def sync_from_state(self) -> None:
        self.synced = True


class _NavStateStub:
    def __init__(self) -> None:
        self.can_go_back = True
        self.segments = ("Help", "Current")
        self._back_payload = ("Back title", "Back body")
        self._jump_payload = ("Jump title", "Jump body")

    def back(self) -> tuple[str, str]:
        return self._back_payload

    def jump_to(self, _index: int):
        return self._jump_payload


class TestCommandHelpScreen:
    """Verify command help popup helper behavior."""

    def test_extract_title_returns_h1_or_empty(self) -> None:
        screen = CommandHelpScreen("Help", "# Intro\nbody")

        assert screen._extract_title("# Intro\ntext") == "Intro"  # noqa: SLF001
        assert screen._extract_title("no heading") == ""  # noqa: SLF001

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

        screen._apply_payload(("New title", "New body"))  # noqa: SLF001

        assert title.updated[-1] == "New title"
        assert search.value == ""
        assert screen.body_text == "New body"
        assert body.updated[-1] == "New body"

    def test_render_body_filters_and_uses_no_match_fallback(self, monkeypatch) -> None:
        screen = CommandHelpScreen("Help", "alpha\nbeta\nGamma")
        body = _MarkdownStub()
        screen.query_one = lambda selector, *_: body if selector == "#help-popup-body" else None  # type: ignore[method-assign]
        monkeypatch.setattr(
            "tui_shell.command_help_screen.screen_format",
            lambda *_args, **kwargs: f"No matches for '{kwargs['query']}'.",
        )

        screen._render_body("ga")  # noqa: SLF001
        assert screen.body_text == "Gamma"
        assert body.updated[-1] == "Gamma"

        screen._render_body("zzz")  # noqa: SLF001
        assert screen.body_text == "No matches for 'zzz'."
        assert body.updated[-1] == "No matches for 'zzz'."

    def test_back_and_breadcrumb_selection_route_payloads(self) -> None:
        screen = CommandHelpScreen("Help", "Body")
        nav_state = _NavStateStub()
        breadcrumb = _BreadcrumbStub()
        screen._nav_state = nav_state  # noqa: SLF001
        def query_one(selector: str, *_args):
            if selector == "#help-popup-breadcrumb":
                return breadcrumb
            return None

        screen.query_one = query_one  # type: ignore[method-assign]
        applied: list[tuple[str, str] | None] = []
        screen._apply_payload = lambda payload: applied.append(payload)  # type: ignore[method-assign]  # noqa: SLF001

        screen._navigate_back()  # noqa: SLF001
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
