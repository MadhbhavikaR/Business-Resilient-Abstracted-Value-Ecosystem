"""Textual pilot checks for the live terminal view (``!!pi``)."""

from __future__ import annotations

import asyncio

from textual.widgets import Input

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_view import (
    LIVE_VIEW_ID,
    LiveTerminalView,
)
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from doubles.extensions.brave_terminal.fake_live_session import FakeLiveSession


def test_live_view_forwards_keys_exits_on_ctrl_q_and_restores_command_input() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        session = FakeLiveSession()
        exits: list[int] = []
        async with app.run_test() as pilot:
            command_input = app.query_one("#command-input", Input)
            app.start_live_terminal(session, lambda: exits.append(1))
            await pilot.pause()
            view = app.query_one(f"#{LIVE_VIEW_ID}", LiveTerminalView)
            assert view.has_focus

            await pilot.press("enter")
            await pilot.press("tab")
            await pilot.press("up")
            await pilot.press("a")
            await pilot.pause()
            assert session.writes == [b"\r", b"\t", b"\x1b[A", b"a"]
            assert command_input.value == ""

            await pilot.press("ctrl+q")
            await pilot.pause()
            assert exits == [1]
            assert app.is_running
            assert command_input.has_focus
            assert not app.query(f"#{LIVE_VIEW_ID}")

    asyncio.run(scenario())


def test_read_only_hides_command_center_and_restores_focus() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            center = app.query_one("#command-center")
            command_input = app.query_one("#command-input", Input)
            command_input.focus()
            await pilot.pause()

            app.set_command_center_read_only(True)
            await pilot.pause()
            assert center.display is False

            app.set_command_center_read_only(False)
            await pilot.pause()
            assert center.display is True
            assert command_input.has_focus

    asyncio.run(scenario())


def test_live_session_blocks_header_click_and_panels_until_it_exits() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        session = FakeLiveSession()
        async with app.run_test() as pilot:
            app.start_live_terminal(session, lambda: None)
            await pilot.pause()

            await pilot.click("#header")
            await pilot.pause()
            assert not app.query("#notifications-page")
            app.open_notifications_page([])
            await pilot.pause()
            assert not app.query("#notifications-page")

            await pilot.press("ctrl+q")
            await pilot.pause()
            app.open_notifications_page([])
            await pilot.pause()
            assert len(app.query("#notifications-page")) == 1

    asyncio.run(scenario())


def test_live_view_ends_when_session_stops_on_its_own() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        session = FakeLiveSession()
        exits: list[int] = []
        async with app.run_test() as pilot:
            app.start_live_terminal(session, lambda: exits.append(1))
            await pilot.pause()
            session.is_running = False
            for _ in range(10):
                await pilot.pause(0.05)
                if exits and not app.query(f"#{LIVE_VIEW_ID}"):
                    break

            assert exits == [1]
            assert not app.query(f"#{LIVE_VIEW_ID}")

    asyncio.run(scenario())
