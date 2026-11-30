"""Regression tests for the command palette, notify kwargs, and prompt editor."""

import asyncio

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_markdown_editor_screen import (
    MarkdownEditorScreen,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


def test_palette_lists_help_extensions_notifications_and_logs() -> None:
    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            titles = {command.title for command in app.get_system_commands(app.screen)}
            assert {"Help", "Extensions", "Notifications", "Logs"} <= titles

    asyncio.run(_scenario())


def test_palette_entries_run_their_commands() -> None:
    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        executed: list[str] = []
        app.execute_command = lambda raw, clear_after=True: executed.append(raw)  # type: ignore[method-assign]
        async with app.run_test() as pilot:
            await pilot.pause()
            commands = {command.title: command for command in app.get_system_commands(app.screen)}
            for title in ("Help", "Extensions", "Notifications", "Logs"):
                commands[title].callback()
        assert executed == ["/help", "/extensions:list", "/notifications", "/logs"]

    asyncio.run(_scenario())


def test_notify_accepts_textual_keyword_arguments() -> None:
    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.notify("Saved screenshot", title="Screenshot", severity="information")

    asyncio.run(_scenario())


def test_prompt_editor_opens_with_current_command_text() -> None:
    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.action_prompt_editor()
            await pilot.pause()
            assert isinstance(app._activity_panel, MarkdownEditorScreen)

    asyncio.run(_scenario())


def test_command_palette_stays_closed_while_master_key_is_locked() -> None:
    from textual.command import CommandPalette

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_locked_mode(True)
            app.action_command_palette()
            await pilot.pause()
            assert not CommandPalette.is_open(app)

            app.set_locked_mode(False)
            app.action_command_palette()
            await pilot.pause()
            assert CommandPalette.is_open(app)

    asyncio.run(_scenario())
