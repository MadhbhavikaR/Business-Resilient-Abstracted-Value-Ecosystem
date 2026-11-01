"""Tests for the shared breadcrumb navigation widget."""

import asyncio

from textual.app import App, ComposeResult
from brave_tui_sdk.breadcrumb_state import BreadcrumbState

from tui_breadcrumbs.breadcrumb import Breadcrumb
from tui_breadcrumbs.breadcrumb_segment_selected import BreadcrumbSegmentSelected


class _HostApp(App[None]):
    def compose(self) -> ComposeResult:
        yield Breadcrumb("Extensions", "Installed", id="crumb")
        yield Breadcrumb(id="empty-crumb")


def test_segments_render_joined_by_separator():
    async def scenario() -> None:
        app = _HostApp()
        async with app.run_test(size=(60, 12)) as pilot:
            await pilot.pause()
            crumb = app.query_one("#crumb", Breadcrumb)
            assert crumb.segments == ("Extensions", "Installed")
            assert str(crumb.content) == "Extensions > Installed"

    asyncio.run(scenario())


def test_single_and_empty_trails_have_no_separator():
    async def scenario() -> None:
        app = _HostApp()
        async with app.run_test(size=(60, 12)) as pilot:
            await pilot.pause()
            crumb = app.query_one("#crumb", Breadcrumb)
            crumb.set_segments("Help")
            assert str(crumb.content) == "Help"
            empty = app.query_one("#empty-crumb", Breadcrumb)
            assert empty.segments == ()
            assert str(empty.content) == ""

    asyncio.run(scenario())


def test_set_segments_replaces_trail():
    async def scenario() -> None:
        app = _HostApp()
        async with app.run_test(size=(60, 12)) as pilot:
            await pilot.pause()
            crumb = app.query_one("#crumb", Breadcrumb)
            crumb.set_segments("Help", "Commands", "/status")
            assert crumb.segments == ("Help", "Commands", "/status")
            assert str(crumb.content) == "Help > Commands > /status"

    asyncio.run(scenario())


def test_bound_state_sync_and_click_payload() -> None:
    state = BreadcrumbState("Help", "Root", payload=("root", "body"))
    state.push("Child", payload=("child", "details"))

    class _StateHost(App[None]):
        def __init__(self) -> None:
            super().__init__()
            self.selected: BreadcrumbSegmentSelected | None = None

        def compose(self) -> ComposeResult:
            yield Breadcrumb(state=state, id="state-crumb")

        def on_breadcrumb_segment_selected(self, event: BreadcrumbSegmentSelected) -> None:
            self.selected = event

    async def scenario() -> None:
        app = _StateHost()
        async with app.run_test(size=(80, 12)) as pilot:
            await pilot.pause()
            crumb = app.query_one("#state-crumb", Breadcrumb)
            assert crumb.segments == ("Help", "Root", "Child")

            await pilot.click("#state-crumb", offset=(8, 0))
            await pilot.pause()

            assert app.selected is not None
            assert app.selected.index == 1
            assert app.selected.label == "Root"
            assert app.selected.payload == ("root", "body")
            assert app.selected.segments == ("Help", "Root", "Child")

    asyncio.run(scenario())
