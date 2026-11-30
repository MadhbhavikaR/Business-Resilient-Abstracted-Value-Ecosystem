"""Tests for extensions page table interactions."""

import asyncio

from textual.coordinate import Coordinate
from textual.widgets import DataTable, Input

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.footer.brave_tui_footer_widget import FooterWidget
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


def test_extensions_page_f2_edits_selected_cell_inline() -> None:
    registry = CommandRegistry()
    app = TuiApp(registry, EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_extensions_page(
                entries=[
                    {
                        "name": "auth",
                        "version": "1.0",
                        "description": "Auth token provider",
                        "entry_point": "auth_ext:AuthExtension",
                    }
                ],
                sources=[],
            )
            await pilot.pause()

            table = app.screen.query_one("#extensions-table", DataTable)
            table.focus()
            table.cursor_coordinate = Coordinate(0, 2)
            await pilot.pause()
            await pilot.press("f2")
            await pilot.pause()
            editor = app.screen.query_one("#extensions-inline-editor", Input)
            assert editor.display is True

            editor.value = "Identity module"
            editor.cursor_position = len(editor.value)
            await pilot.press("enter")
            await pilot.pause()

            assert editor.display is False
            assert str(table.get_cell_at(Coordinate(0, 2))) == "Identity module"

    asyncio.run(_scenario())


def test_extensions_page_enter_still_opens_extension_settings() -> None:
    registry = CommandRegistry()
    registry.register(
        "/extension:settings",
        handler=lambda _app, args: f"settings opened: {args[0] if args else '<missing>'}",
        allow_when_locked=True,
    )
    app = TuiApp(registry, EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_extensions_page(
                entries=[
                    {
                        "name": "auth",
                        "version": "1.0",
                        "description": "Auth token provider",
                        "entry_point": "auth_ext:AuthExtension",
                    }
                ],
                sources=[],
            )
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()

            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "settings opened: auth"

    asyncio.run(_scenario())
