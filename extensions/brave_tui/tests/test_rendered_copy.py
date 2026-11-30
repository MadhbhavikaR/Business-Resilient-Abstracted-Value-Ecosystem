"""Tests for copy shortcuts on rendered (non-editable) text."""

import asyncio

from textual.selection import Selection
from textual.widgets import Input, Static

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


def _run(scenario) -> None:
    app = TuiApp(CommandRegistry(), EventBus())
    app.copied = []
    app.copy_to_clipboard = lambda text: app.copied.append(text)

    async def _main() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await scenario(app, pilot)

    asyncio.run(_main())


def test_ctrl_c_copies_rendered_text_when_editable_field_has_no_selection() -> None:
    async def _scenario(app: TuiApp, pilot) -> None:
        static = Static("Hello static text", id="copy-probe-static")
        await app.screen.mount(static)
        await pilot.pause()
        app.screen.query_one("#command-input", Input).focus()
        await pilot.pause()

        await pilot.mouse_down(static, offset=(0, 0))
        await pilot.hover(static, offset=(6, 0))
        await pilot.mouse_up(static, offset=(6, 0))
        await pilot.pause()
        await pilot.press("ctrl+c")
        await pilot.pause()

        assert app.copied == ["Hello s"]

    _run(_scenario)


def test_ctrl_c_copies_selected_editable_text_before_screen_selection() -> None:
    async def _scenario(app: TuiApp, pilot) -> None:
        field = app.screen.query_one("#command-input", Input)
        field.value = "abc"
        field.focus()
        await pilot.pause()
        field.selection = Selection(0, 2)
        await pilot.pause()
        await pilot.press("ctrl+c")
        await pilot.pause()

        assert app.copied == ["ab"]

    _run(_scenario)
