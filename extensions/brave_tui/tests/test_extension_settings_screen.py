"""Tests for extension settings pagination, search, and key handling."""

import asyncio

from textual.coordinate import Coordinate
from textual.widgets import DataTable, Input

from brave_tui.tui_dashboard.workspace.components.settings.brave_tui_settings_screen import (
    ExtensionSettingsScreen,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_events.brave_tui_event_bus import EventBus


async def _mount_settings(app: TuiApp, panel: ExtensionSettingsScreen) -> ExtensionSettingsScreen:
    await app.screen.mount(panel)
    return panel


def test_settings_bsml_attribute_defaults_and_optional_overrides() -> None:
    screen = ExtensionSettingsScreen(
        extension_name="demo",
        version="1.0",
        entry_point="demo_ext:DemoExtension",
        defaults={"a": 1},
        overrides={},
        config_overrides={
            "data-key-dismiss": "x",
            "data-key-enter": "enter",
            "data-column-override-index": "3",
            "data-cursor-type": "cell",
        },
    )

    assert screen._dismiss_key == "x"
    assert screen._enter_keys == {"enter"}
    assert screen._override_column == 3
    assert screen._table_cursor_type == "cell"


def test_settings_pagination_prev_next_work_even_when_input_is_focused():
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {f"key_{index:02d}": index for index in range(12)}
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="demo",
                    version="1.0",
                    entry_point="demo_ext:DemoExtension",
                    defaults=defaults,
                    overrides={},
                    page_size=5,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)
            assert "page 1/3 prev:disabled next:enabled" in str(
                screen.query_one("#settings-page-pagination").render()
            )

            await pilot.press("n")
            await pilot.pause()
            assert "page 2/3 prev:enabled next:enabled" in str(
                screen.query_one("#settings-page-pagination").render()
            )

            await pilot.press("p")
            await pilot.pause()
            assert "page 1/3 prev:disabled next:enabled" in str(
                screen.query_one("#settings-page-pagination").render()
            )

    asyncio.run(_scenario())


def test_settings_search_filters_keys_and_shows_description_column():
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {
            "providers.marketplace.client_id": "one",
            "providers.marketplace.flow": "device_code",
            "providers.microsoft.client_id": "two",
            "token_url": "https://example/token",
        }
        descriptions = {
            "providers.marketplace.client_id": "OAuth client ID for provider.",
            "providers.marketplace.flow": "Auth flow for provider.",
            "providers.microsoft.client_id": "OAuth client ID for provider.",
            "token_url": "Token endpoint URL.",
        }
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="auth",
                    version="1.0",
                    entry_point="auth_ext:AuthExtension",
                    defaults=defaults,
                    overrides={},
                    descriptions=descriptions,
                    page_size=2,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)

            search = screen.query_one("#settings-page-search")
            search.value = "providers.microsoft"
            await pilot.pause()

            table = screen.query_one("#settings-page-table")
            first_row_key = str(table.get_cell_at((0, 0)))
            first_row_description = str(table.get_cell_at((0, 2)))
            assert first_row_key == "providers.microsoft.client_id"
            assert first_row_description == "OAuth client ID for provider."
            assert "page 1/1 prev:disabled next:disabled" in str(
                screen.query_one("#settings-page-pagination").render()
            )

    asyncio.run(_scenario())


def test_settings_group_cycle_moves_to_next_prefix_group():
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {
            "api.base_url": "https://example",
            "providers.marketplace.client_id": "one",
            "providers.marketplace.flow": "device_code",
            "token_url": "https://example/token",
        }
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="auth",
                    version="1.0",
                    entry_point="auth_ext:AuthExtension",
                    defaults=defaults,
                    overrides={},
                    page_size=10,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)

            table = screen.query_one("#settings-page-table")
            assert str(table.get_cell_at((0, 0))) == "api.base_url"

            await pilot.press("g")
            await pilot.pause()
            assert str(table.get_cell_at((1, 0))) == "providers.marketplace.client_id"

            await pilot.press("g")
            await pilot.pause()
            assert str(table.get_cell_at((3, 0))) == "token_url"

    asyncio.run(_scenario())


def test_settings_keyboard_modes_and_inline_edit_flow():
    registry = CommandRegistry()
    registry.register("/extension:set", handler=lambda _app, _args: "ok")
    registry.register("/extension:reset", handler=lambda _app, _args: "ok")

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {
            "api.base_url": "https://old.example",
            "providers.marketplace.client_id": "one",
        }
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="auth",
                    version="1.0",
                    entry_point="auth_ext:AuthExtension",
                    defaults=defaults,
                    overrides={},
                    page_size=10,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)
            table = screen.query_one("#settings-page-table", DataTable)

            assert table.cursor_type == "row"

            await pilot.press("enter")
            await pilot.pause()
            assert table.cursor_type == "cell"

            await pilot.press("right", "right", "right", "right")
            await pilot.pause()

            await pilot.press("enter")
            await pilot.pause()
            editor = screen.query_one("#settings-page-input", Input)
            assert app.focused is editor

            editor.value = "https://new.example"
            await pilot.press("enter")
            await pilot.pause()

            assert app.focused is table
            assert str(table.get_cell_at((0, 4))) == "https://new.example"

            await pilot.press("escape")
            await pilot.pause()
            assert table.cursor_type == "row"

    asyncio.run(_scenario())


def test_settings_keyboard_edit_targets_current_row_not_first_row():
    registry = CommandRegistry()
    registry.register("/extension:set", handler=lambda _app, _args: "ok")
    registry.register("/extension:reset", handler=lambda _app, _args: "ok")

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {
            "api.base_url": "https://old.example",
            "providers.marketplace.client_id": "one",
            "providers.marketplace.flow": "device_code",
        }
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="auth",
                    version="1.0",
                    entry_point="auth_ext:AuthExtension",
                    defaults=defaults,
                    overrides={},
                    page_size=10,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)
            table = screen.query_one("#settings-page-table", DataTable)

            await pilot.press("down", "down")
            await pilot.pause()
            assert str(table.get_cell_at((2, 0))) == "providers.marketplace.flow"

            await pilot.press("enter")
            await pilot.pause()
            await pilot.press("right", "right", "right", "right")
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()

            editor = screen.query_one("#settings-page-input", Input)
            assert app.focused is editor
            editor.value = "client_credentials"

            await pilot.press("enter")
            await pilot.pause()

            assert str(table.get_cell_at((2, 4))) == "client_credentials"
            assert str(table.get_cell_at((0, 4))) == "-"

    asyncio.run(_scenario())


def test_settings_action_start_cell_mode_transitions_and_activates() -> None:
    screen = ExtensionSettingsScreen(
        extension_name="auth",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
        defaults={"a": 1},
        overrides={},
        page_size=1,
    )
    calls: list[str] = []

    screen._sync_selected_from_table = lambda _row=None: calls.append("sync")  # type: ignore[method-assign]
    screen._enter_cell_mode_for_selected_row = lambda: calls.append("enter")  # type: ignore[method-assign]
    screen._activate_selected_cell = lambda: calls.append("activate")  # type: ignore[method-assign]

    screen._table_mode = "row"
    screen.action_start_cell_mode()
    assert calls == ["sync", "enter"]

    calls.clear()
    screen._table_mode = "cell"
    screen.action_start_cell_mode()
    assert calls == ["activate"]


def test_settings_close_event_reports_dirty_session_state() -> None:
    screen = ExtensionSettingsScreen(
        extension_name="auth",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
        defaults={"a": 1},
        overrides={},
        page_size=1,
    )
    events: list[tuple[str, bool]] = []
    dismissed: list[bool] = []

    screen.post_message = lambda event: events.append((event.extension_name, event.dirty))  # type: ignore[method-assign]
    screen.close_panel = lambda: dismissed.append(True)  # type: ignore[method-assign]

    screen._session_dirty = False
    screen._close_screen()
    assert events == [("auth", False)]
    assert dismissed == [True]

    events.clear()
    dismissed.clear()
    screen._session_dirty = True
    screen._close_screen()
    assert events == [("auth", True)]
    assert dismissed == [True]


def test_settings_reset_noop_does_not_emit_reset_event() -> None:
    screen = ExtensionSettingsScreen(
        extension_name="auth",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
        defaults={"api.url": "https://example"},
        overrides={},
        page_size=1,
    )
    screen._selected_key = "api.url"
    posted: list[object] = []
    screen.post_message = lambda event: posted.append(event)  # type: ignore[method-assign]
    screen._show_message = lambda _text: None  # type: ignore[method-assign]

    screen._reset_selected(sync_from_table=False)

    assert posted == []
    assert screen._session_dirty is False


def test_settings_click_editable_cell_enters_edit_mode():
    registry = CommandRegistry()
    registry.register("/extension:set", handler=lambda _app, _args: "ok")
    registry.register("/extension:reset", handler=lambda _app, _args: "ok")

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        defaults = {
            "api.base_url": "https://example",
            "providers.marketplace.client_id": "one",
        }
        async with app.run_test(size=(100, 28)) as pilot:
            await pilot.pause()
            screen = await _mount_settings(
                app,
                ExtensionSettingsScreen(
                    extension_name="auth",
                    version="1.0",
                    entry_point="auth_ext:AuthExtension",
                    defaults=defaults,
                    overrides={},
                    page_size=10,
                ),
            )
            await pilot.pause()

            assert isinstance(screen, ExtensionSettingsScreen)
            event = type("_CellEvent", (), {"coordinate": Coordinate(0, 4)})()
            screen.on_data_table_cell_selected(event)
            await pilot.pause()

            editor = screen.query_one("#settings-page-input", Input)
            assert app.focused is editor

    asyncio.run(_scenario())


def _settings_app_with_list_stub(calls: list[str]) -> TuiApp:
    registry = CommandRegistry()
    registry.register("/extension:list", handler=lambda _app, _args: calls.append("list") or "ok")
    return TuiApp(registry, EventBus())


def test_b_goes_back_to_extensions_list_and_closes_settings() -> None:
    calls: list[str] = []

    async def _scenario() -> None:
        app = _settings_app_with_list_stub(calls)
        async with app.run_test(size=(120, 36)) as pilot:
            await pilot.pause()
            app.open_extension_settings_page("demo", "1", "x:Y", {"a": 1}, {}, {})
            await pilot.pause()
            await pilot.press("b")
            await pilot.pause()
            assert not isinstance(app._activity_panel, ExtensionSettingsScreen)
            assert calls == ["list"]

    asyncio.run(_scenario())


def test_escape_closes_settings_without_opening_extensions_list() -> None:
    calls: list[str] = []

    async def _scenario() -> None:
        app = _settings_app_with_list_stub(calls)
        async with app.run_test(size=(120, 36)) as pilot:
            await pilot.pause()
            app.open_extension_settings_page("demo", "1", "x:Y", {"a": 1}, {}, {})
            await pilot.pause()
            await pilot.press("escape")
            await pilot.pause()
            assert app._activity_panel is None
            assert calls == []

    asyncio.run(_scenario())


def test_clicking_root_breadcrumb_segment_goes_back_to_extensions_list() -> None:
    calls: list[str] = []

    async def _scenario() -> None:
        app = _settings_app_with_list_stub(calls)
        async with app.run_test(size=(120, 36)) as pilot:
            await pilot.pause()
            app.open_extension_settings_page("demo", "1", "x:Y", {"a": 1}, {}, {})
            await pilot.pause()
            await pilot.click("#settings-page-breadcrumb", offset=(1, 0))
            await pilot.pause()
            assert not isinstance(app._activity_panel, ExtensionSettingsScreen)
            assert calls == ["list"]

    asyncio.run(_scenario())
