"""Regression: the sessions sidebar lists the default session created at startup."""

import asyncio

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_card_widget import (
    SessionCardWidget,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from doubles.extensions.brave_tui.empty_then_default_source import _EmptyThenDefaultSource
from doubles.extensions.brave_tui.fake_listener import _FakeListener


def test_default_session_created_at_startup_is_listed_in_sidebar() -> None:
    source = _EmptyThenDefaultSource()
    app = TuiApp(CommandRegistry(), EventBus())
    app.bind_session_sidebar(source)  # type: ignore[arg-type]
    app.session_listener = _FakeListener(source)  # type: ignore[assignment]

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.pause()
            card_ids = [card.session_id for card in app.query(SessionCardWidget)]
            assert card_ids == ["default-1"]

    asyncio.run(_scenario())
