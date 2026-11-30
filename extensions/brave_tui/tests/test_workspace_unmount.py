"""Regression: the final autosave on unmount must not query the detached workspace."""

import asyncio

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from doubles.extensions.brave_tui.recording_listener import _RecordingListener


def test_autosave_on_unmount_still_reads_bottom_panel() -> None:
    app = TuiApp(CommandRegistry(), EventBus())
    listener = _RecordingListener(app)
    app.session_listener = listener  # type: ignore[assignment]

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.show_bottom_panel("notes", "kept across quit")
            await pilot.pause()

    asyncio.run(_scenario())

    assert listener.saved is not None
    assert any("kept across quit" in str(block) for block in listener.saved)


def test_show_bottom_panel_keeps_earlier_output_before_quit() -> None:
    app = TuiApp(CommandRegistry(), EventBus())
    listener = _RecordingListener(app)
    app.session_listener = listener  # type: ignore[assignment]

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.show_bottom_panel("first", "earlier output")
            await pilot.pause()
            app.show_bottom_panel("second", "later output")
            await pilot.pause()

    asyncio.run(_scenario())

    assert listener.saved is not None
    saved = [str(block) for block in listener.saved]
    assert any("earlier output" in block for block in saved)
    assert any("later output" in block for block in saved)
