"""Tests for the sessions sidebar shown beside the workspace."""

import asyncio

from textual.widgets import Input, Static

from brave.core.session.session_record import SessionRecord
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_card_widget import (
    SessionCardWidget,
)
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_widget import (
    CURRENT_DELETE_TEXT,
    SessionSidebarWidget,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from doubles.extensions.brave_tui.fake_source import _FakeSource


def _record(session_id: str, name: str, updated_at: str) -> SessionRecord:
    return SessionRecord(
        session_id=session_id,
        name=name,
        cwd="/work",
        created_at="2026-11-03T10:00:00",
        updated_at=updated_at,
    )


def _records() -> list[SessionRecord]:
    return [
        _record("s-alpha", "alpha", "2026-11-03T10:00:00"),
        _record("s-beta", "beta", "2026-11-03T12:00:00"),
    ]


def _sidebar(app: TuiApp) -> SessionSidebarWidget:
    return app.query_one(SessionSidebarWidget)


def _card_ids(app: TuiApp) -> list[str]:
    return [card.session_id for card in app.query(SessionCardWidget)]


def _message(app: TuiApp) -> str:
    return str(app.query_one("#session-sidebar-message", Static).render())


def test_sidebar_lists_active_first_then_newest_and_marks_current() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            await pilot.pause()

            assert _card_ids(app) == ["s-alpha", "s-beta"]
            current_card = [c for c in app.query(SessionCardWidget) if c.session_id == "s-alpha"]
            assert current_card[0].has_class("-current")

    asyncio.run(_scenario())


def test_sidebar_enter_switches_to_highlighted_session() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("down")
            await pilot.press("enter")
            await pilot.pause()

            assert source.switched == ["s-beta"]

    asyncio.run(_scenario())


def test_sidebar_escape_returns_focus_to_command_input() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("escape")
            await pilot.pause()

            assert app.query_one("#command-input", Input).has_focus

    asyncio.run(_scenario())


def test_ctrl_r_toggles_sidebar_visibility() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            await pilot.pause()
            assert _sidebar(app).display is True

            await pilot.press("ctrl+r")
            await pilot.pause()
            assert _sidebar(app).display is False

            await pilot.press("ctrl+r")
            await pilot.pause()
            assert _sidebar(app).display is True

    asyncio.run(_scenario())


def test_f2_rename_saves_new_name() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("f2")
            await pilot.pause()
            app.query_one("#session-sidebar-search", Input).value = "gamma"
            await pilot.press("enter")
            await pilot.pause()

            assert source.renamed == [("s-alpha", "gamma")]

    asyncio.run(_scenario())


def test_f2_rename_escape_cancels_without_saving() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("f2")
            await pilot.press("escape")
            await pilot.pause()

            assert source.renamed == []

    asyncio.run(_scenario())


def test_ctrl_d_needs_second_press_to_delete() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("down")
            await pilot.press("ctrl+d")
            await pilot.pause()
            assert source.deleted == []

            await pilot.press("ctrl+d")
            await pilot.pause()
            assert source.deleted == ["s-beta"]

    asyncio.run(_scenario())


def test_active_session_cannot_be_deleted_from_sidebar() -> None:
    source = _FakeSource(_records(), current_id="s-beta")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("ctrl+d")
            await pilot.press("ctrl+d")
            await pilot.pause()

            assert source.deleted == []
            assert _message(app) == CURRENT_DELETE_TEXT

    asyncio.run(_scenario())


def test_search_filters_cards_by_name() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            app.query_one("#session-sidebar-search", Input).value = "bet"
            await pilot.pause()
            await pilot.pause()

            assert _card_ids(app) == ["s-beta"]

    asyncio.run(_scenario())


def test_unbound_sidebar_reports_unavailable() -> None:
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.pause()

            assert _card_ids(app) == []
            assert "sessions unavailable" in _message(app)

    asyncio.run(_scenario())


def test_sidebar_is_visible_beside_workspace_at_default_width() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def run() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()
            workspace = app.query_one("#workspace")
            sidebar = _sidebar(app)
            assert sidebar.region.width == 38
            assert workspace.region.right <= sidebar.region.x
            assert sidebar.region.right <= app.size.width

    asyncio.run(run())


def test_command_run_in_app_refreshes_visible_sidebar() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    reads: list[int] = []
    original_records = source.records

    def counting_records() -> list[SessionRecord]:
        reads.append(1)
        return original_records()

    source.records = counting_records  # type: ignore[method-assign]
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()
            before = len(reads)

            app.execute_command("/no-such-command")
            await pilot.pause()

            assert len(reads) > before

    asyncio.run(_scenario())


def test_f2_rename_with_real_controller_renames_session(tmp_path) -> None:
    from brave.core.secrets.session_secret_store import SessionSecretStore
    from brave.core.session.session_service import SessionService
    from brave_core_sdk import SessionStateRegistry
    from brave_tui.tui_runtime_pkg.brave_tui_session_commands import SessionCommands
    from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController
    from brave_tui.tui_runtime_pkg.brave_tui_session_sidebar_adapter import SessionSidebarAdapter

    class _Surface:
        def snapshot_bottom_panel(self):
            return []

        def load_bottom_panel(self, blocks) -> None:
            return None

        def notify(self, message: str) -> None:
            return None

        def set_workflow_locked(self, locked: bool) -> None:
            return None

        def command_running(self) -> bool:
            return False

        def restore_screen(self, name) -> None:
            return None

    secrets = SessionSecretStore(tmp_path / "secrets.enc", master_key=b"k", allow_managed_key=False)
    service = SessionService.open(secrets, home=tmp_path / "home")
    controller = SessionController(service, SessionStateRegistry())
    controller.attach(_Surface())
    active = service.current()
    assert active is not None
    source = SessionSidebarAdapter(lambda: controller, SessionCommands(lambda: controller))
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()

            await pilot.press("f2")
            await pilot.pause()
            app.query_one("#session-sidebar-search", Input).value = "renamed-live"
            await pilot.press("enter")
            await pilot.pause()

            current = service.current()
            assert current is not None
            assert current.name == "renamed-live"
            await pilot.pause()
            card_text = " ".join(str(card._body.render()) for card in app.query(SessionCardWidget))
            assert "renamed-live" in card_text

    asyncio.run(_scenario())


def test_f2_renames_selected_session_while_command_input_has_focus() -> None:
    source = _FakeSource(_records(), current_id="s-alpha")
    app = TuiApp(CommandRegistry(), EventBus())

    async def _scenario() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            app.bind_session_sidebar(source)
            app.show_session_sidebar()
            await pilot.pause()
            app.query_one("#command-input", Input).focus()
            await pilot.pause()

            await pilot.press("f2")
            await pilot.pause()
            app.query_one("#session-sidebar-search", Input).value = "delta"
            await pilot.press("enter")
            await pilot.pause()

            assert source.renamed == [("s-alpha", "delta")]

    asyncio.run(_scenario())
