"""Tests for Textual shell composition and command submission."""

import asyncio
from types import SimpleNamespace
from textual.app import ComposeResult
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widgets import Input
from textual.widgets import Static

from tui_events.event_bus import EventBus
from tui_runtime_pkg.tui_runtime import TuiRuntime
from tui_shell.command_center import CommandCenterWidget
from tui_shell.command_help_screen import CommandHelpScreen
from tui_shell.commands import CommandRegistry
from tui_shell.extension_settings_screen import ExtensionSettingsScreen
from tui_shell.footer import FooterWidget
from tui_shell.login_screen import LoginScreen
from tui_shell.tui_app import TuiApp, _runtime_logs


class _GenericModal(ModalScreen[None]):
    def compose(self) -> ComposeResult:
        yield Static("Generic popup", id="generic-popup-label")


def test_editable_clipboard_shortcuts_support_ctrl_and_super_keys() -> None:
    called: list[str] = []
    focused = Input()
    focused.action_copy = lambda: called.append("copy")  # type: ignore[method-assign]

    class _Event:
        def __init__(self, key: str) -> None:
            self.key = key
            self.prevented = False
            self.stopped = False

        def prevent_default(self) -> None:
            self.prevented = True

        def stop(self) -> None:
            self.stopped = True

    app_like = SimpleNamespace(focused=focused)
    ctrl_event = _Event("ctrl+c")
    super_event = _Event("super+c")

    assert TuiApp._handle_editable_clipboard_shortcuts(app_like, ctrl_event) is True
    assert TuiApp._handle_editable_clipboard_shortcuts(app_like, super_event) is True
    assert called == ["copy", "copy"]
    assert ctrl_event.prevented is True and ctrl_event.stopped is True
    assert super_event.prevented is True and super_event.stopped is True


def test_set_footer_message_logs_status_for_runtime_log_capture() -> None:
    registry = CommandRegistry()
    app = TuiApp(registry, EventBus(), footer_rows=1)
    sentinel = "status: runtime-log-store sentinel"
    before = sum(
        1
        for item in _runtime_logs.list_items()
        if item["logger"] == "brave.tui.footer" and "runtime-log-store sentinel" in item["message"]
    )

    app.set_footer_message(sentinel)

    after = sum(
        1
        for item in _runtime_logs.list_items()
        if item["logger"] == "brave.tui.footer" and "runtime-log-store sentinel" in item["message"]
    )
    assert after == before + 1


def test_logs_command_emits_single_footer_status_message() -> None:
    runtime = TuiRuntime()
    before_count = 0
    after_count = 0

    async def _scenario() -> None:
        nonlocal before_count, after_count
        app = TuiApp(runtime.commands, runtime.event_bus, footer_rows=1)
        runtime._active_app = app
        async with app.run_test() as pilot:
            await pilot.pause()
            before_count = sum(
                1
                for item in _runtime_logs.list_items()
                if item["message"].startswith("footer status: logs:")
            )
            app.execute_command("/logs")
            await pilot.pause()
            after_count = sum(
                1
                for item in _runtime_logs.list_items()
                if item["message"].startswith("footer status: logs:")
            )

    asyncio.run(_scenario())

    assert after_count == before_count + 1


def test_extension_settings_events_use_runtime_deferred_reload_hooks() -> None:
    registry = CommandRegistry()
    app = TuiApp(registry, EventBus(), footer_rows=1)
    footer_messages: list[str] = []

    class _RuntimeStub:
        def __init__(self) -> None:
            self.saved: list[tuple[str, str, object, bool]] = []
            self.reset: list[tuple[str, str, bool]] = []
            self.finalize_calls = 0

        def save_extension_setting(
            self,
            extension_name: str,
            key: str,
            value: object,
            *,
            defer_reload: bool,
        ) -> str:
            self.saved.append((extension_name, key, value, defer_reload))
            return "saved deferred"

        def reset_extension_setting(
            self,
            extension_name: str,
            key: str,
            *,
            defer_reload: bool,
        ) -> str:
            self.reset.append((extension_name, key, defer_reload))
            return "reset deferred"

        def finalize_settings_changes(self) -> str:
            self.finalize_calls += 1
            return "finalized on close"

    runtime = _RuntimeStub()
    app.runtime = runtime  # type: ignore[attr-defined]
    app.set_footer_message = lambda message: footer_messages.append(message)  # type: ignore[method-assign]

    app.on_extension_settings_screen_setting_updated(
        ExtensionSettingsScreen.SettingUpdated("auth", "providers.marketplace.flow", "device_code")
    )
    app.on_extension_settings_screen_setting_reset(
        ExtensionSettingsScreen.SettingReset("auth", "providers.marketplace.flow")
    )
    app.on_extension_settings_screen_session_closed(
        ExtensionSettingsScreen.SessionClosed("auth", dirty=False)
    )
    app.on_extension_settings_screen_session_closed(
        ExtensionSettingsScreen.SessionClosed("auth", dirty=True)
    )

    assert runtime.saved == [("auth", "providers.marketplace.flow", "device_code", True)]
    assert runtime.reset == [("auth", "providers.marketplace.flow", True)]
    assert runtime.finalize_calls == 1
    assert footer_messages == ["saved deferred", "reset deferred", "finalized on close"]


def test_app_mounts_shell_and_executes_status_command():
    registry = CommandRegistry()
    registry.register(
        "/status",
        description="Show runtime status",
        handler=lambda _app, _args: "runtime healthy",
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/", "s", "t", "a", "t", "u", "s", "enter")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "runtime healthy"
            assert footer.rendered_text.count("\n") == 2
            assert int(app.query_one("#header").styles.height.value) == 4
            assert int(app.query_one("#footer").styles.height.value) == 5

    asyncio.run(_scenario())


def test_command_input_is_not_overwritten_by_footer_status_updates() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            command_input = app.query_one("#command-input", Input)
            command_input.value = "/contracts:get 0197213c-70f2-7f79-9385-ec45413cc2da"
            command_input.cursor_position = len(command_input.value)
            for _ in range(3):
                app.set_footer_message(
                    "status: resolving versions for 0197213c-70f2-7f79-9385-ec45413cc2da"
                )
            await pilot.pause()

            assert command_input.value == "/contracts:get 0197213c-70f2-7f79-9385-ec45413cc2da"
            footer = app.query_one("#footer", FooterWidget)
            assert footer.rendered_text.count("\n") == 2

    asyncio.run(_scenario())


def test_tab_cycles_suggestions_from_input_lane():
    registry = CommandRegistry()
    registry.register(
        "/contracts:render",
        description="Render contract JSON in workspace",
        handler=lambda _app, _args: "ok",
        allow_when_locked=True,
    )
    registry.register(
        "/cancel",
        description="Cancels the active workflow",
        allow_when_locked=True,
        man_page="# /cancel",
    )
    registry.register("/status", description="Show runtime status", allow_when_locked=True)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/")
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            text = command_center.suggestion_text
            assert ">> ? : Help" in text
            assert "/cancel : Cancels the active workflow" in text
            assert "/cancel:? : Detailed command help" in text

            await pilot.press("tab")
            await pilot.pause()
            selected_after_first_tab = command_center.selected_command
            assert selected_after_first_tab is not None
            await pilot.press("tab")
            await pilot.pause()
            selected_after_second_tab = command_center.selected_command
            assert selected_after_second_tab is not None
            assert selected_after_second_tab != selected_after_first_tab

    asyncio.run(_scenario())


def test_enter_accepts_selected_command_before_submit() -> None:
    registry = CommandRegistry()
    submitted: list[str] = []

    def _handler(_app, _args):
        submitted.append("submitted")
        return "submitted command"

    registry.register("/contracts:render", description="Render contract JSON", handler=_handler)
    registry.register("/cancel", description="Cancels active workflow")

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/", "c", "o", "n")
            await pilot.pause()

            center = app.query_one("#command-center", CommandCenterWidget)
            if center.selected_command != "/contracts:render":
                for _ in range(6):
                    await pilot.press("tab")
                    await pilot.pause()
                    if center.selected_command == "/contracts:render":
                        break
            assert center.selected_command == "/contracts:render"

            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one("#command-input", Input).value == "/contracts:render "
            assert submitted == []

            await pilot.press("enter")
            await pilot.pause()
            assert submitted == ["submitted"]

    asyncio.run(_scenario())


def test_escape_closes_suggestions_without_clearing_input() -> None:
    registry = CommandRegistry()
    registry.register("/status", description="Show runtime status")
    registry.register("/session", description="Show current session")

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/", "s")
            await pilot.pause()

            center = app.query_one("#command-center", CommandCenterWidget)
            assert center.suggestions_visible is True
            await pilot.press("escape")
            await pilot.pause()

            assert center.suggestions_visible is False
            assert app.query_one("#command-input", Input).value == "/s"

    asyncio.run(_scenario())


def test_command_input_is_focused_by_default_on_mount():
    registry = CommandRegistry()
    registry.register("/status", description="Show runtime status", allow_when_locked=True)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            focused = app.focused
            assert isinstance(focused, Input)
            assert focused.id == "command-input"

    asyncio.run(_scenario())


def test_super_v_pastes_into_command_input() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.copy_to_clipboard("/status")
            await pilot.click("#command-input")
            await pilot.press("super+v")
            await pilot.pause()
            assert app.query_one("#command-input", Input).value == "/status"

    asyncio.run(_scenario())


def test_super_v_pastes_into_login_field() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_login_page(requires_confirmation=False)
            await pilot.pause()
            assert isinstance(app.screen, LoginScreen)
            app.copy_to_clipboard("master-key")
            await pilot.press("super+v")
            await pilot.pause()
            assert app.screen.query_one("#login-page-key", Input).value == "master-key"

    asyncio.run(_scenario())


def test_workspace_modal_windows_hide_command_center_and_preserve_shell_chrome() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            command_center = app.query_one("#command-center", CommandCenterWidget)

            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert command_center.display is False
            assert app.query_one("#header").display is True
            assert app.query_one("#workspace").display is True
            assert app.query_one("#footer").display is True
            workspace_region = app.query_one("#workspace").region
            assert app.screen.styles.overflow_y == "auto"
            assert app.screen.query_one("#logs-page-panel").styles.overflow_y == "auto"
            top, right, bottom, left = tuple(app.screen.styles.padding)
            assert top == int(workspace_region.y)
            assert left == int(workspace_region.x)
            assert right == int(
                app.size.width - (workspace_region.x + workspace_region.width)
            )
            assert bottom == int(
                app.size.height - (workspace_region.y + workspace_region.height)
            )
            assert app.screen.styles.background.a > 0
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert command_center.display is False
            workspace_region = app.query_one("#workspace").region
            assert app.screen.styles.overflow_y == "auto"
            assert app.screen.query_one("#notifications-page-panel").styles.overflow_y == "auto"
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

            app.open_extensions_page(
                [
                    {
                        "name": "auth",
                        "version": "1.0.0",
                        "description": "Auth",
                        "entry_point": "auth",
                    }
                ],
                ["local:extensions/auth"],
            )
            await pilot.pause()
            assert command_center.display is False
            workspace_region = app.query_one("#workspace").region
            assert app.screen.query_one("#extensions-page-panel").styles.overflow_y == "auto"
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

            app.show_markdown_popup("Help", "# Help")
            await pilot.pause()
            assert command_center.display is False
            workspace_region = app.query_one("#workspace").region
            help_title_region = app.screen.query_one("#help-popup-title").region
            assert help_title_region.y >= workspace_region.y
            assert help_title_region.y + help_title_region.height <= (
                workspace_region.y + workspace_region.height
            )
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

            app.open_login_page(requires_confirmation=False)
            await pilot.pause()
            assert command_center.display is False
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

            callback_values: list[object | None] = []
            app.open_input_form_popup(
                schema={
                    "title": "Input",
                    "fields": [{"name": "value", "label": "Value", "kind": "text"}],
                },
                on_done=lambda payload: callback_values.append(payload),
            )
            await pilot.pause()
            assert command_center.display is False
            app.close_input_form_popup()
            await pilot.pause()
            assert command_center.display is True

    asyncio.run(_scenario())


def test_header_notification_click_opens_center_with_zero_unread() -> None:
    registry = CommandRegistry()
    registry.register(
        "/notifications",
        description="Open notification center",
        handler=lambda app, _args: (
            app.open_notifications_page([{"id": "n1", "read": True, "text": "n"}]) or "opened"
        ),
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_unread_count(0)
            await pilot.pause()
            await pilot.click("#header")
            await pilot.pause()
            assert app.screen.id == "notifications-page"

    asyncio.run(_scenario())


def test_open_notifications_page_replaces_existing_workspace_modal() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert app.screen.id == "logs-page"
            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert app.screen.id == "notifications-page"
            assert app.has_screen("logs-page") is False

    asyncio.run(_scenario())


def test_open_logs_page_replaces_existing_workspace_modal() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert app.screen.id == "notifications-page"
            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert app.screen.id == "logs-page"
            assert app.has_screen("notifications-page") is False

    asyncio.run(_scenario())


def test_logs_page_detail_toggle_switches_to_file_log_entries() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_logs_page(
                [
                    {
                        "timestamp": "-",
                        "level": "INFO",
                        "logger": "runtime",
                        "message": "runtime entry",
                    }
                ],
                detail_loader=lambda: [
                    {
                        "timestamp": "2026-10-26 14:00:00,000",
                        "level": "INFO",
                        "logger": "brave.engine",
                        "message": "file entry",
                    }
                ],
            )
            await pilot.pause()
            message_widget = app.screen.query_one("#logs-page-message", Static)
            assert "runtime activity" in str(message_widget.render())

            await pilot.press("d")
            await pilot.pause()
            message_widget = app.screen.query_one("#logs-page-message", Static)
            assert "file logs" in str(message_widget.render())

    asyncio.run(_scenario())


def test_any_modal_screen_hides_command_center_and_is_workspace_bounded() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            command_center = app.query_one("#command-center", CommandCenterWidget)
            workspace_region = app.query_one("#workspace").region
            app._push_workspace_modal(_GenericModal(id="generic-popup"))  # noqa: SLF001
            await pilot.pause()
            assert command_center.display is False
            app.call_after_refresh(lambda: None)
            await pilot.pause()
            label_region = app.screen.query_one("#generic-popup-label").region
            assert label_region.y >= workspace_region.y
            assert label_region.y + label_region.height <= (
                workspace_region.y + workspace_region.height
            )
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

    asyncio.run(_scenario())


def test_modal_padding_falls_back_to_header_footer_when_workspace_unavailable(
    monkeypatch,
) -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            original_query_one = app.query_one

            def _query_one(selector: str, *args, **kwargs):  # noqa: ANN001
                if selector == "#workspace":
                    raise NoMatches("workspace temporarily unavailable")
                return original_query_one(selector, *args, **kwargs)

            monkeypatch.setattr(app, "query_one", _query_one)

            app._push_workspace_modal(_GenericModal(id="generic-popup"))  # noqa: SLF001
            await pilot.pause()
            header_region = original_query_one("#header").region
            footer_region = original_query_one("#footer").region
            expected_top = int(header_region.y + header_region.height)
            expected_bottom = max(0, int(app.size.height) - int(footer_region.y))
            top, right, bottom, left = tuple(app.screen.styles.padding)
            assert top == expected_top
            assert bottom == expected_bottom
            assert right == 0
            assert left == 0

    asyncio.run(_scenario())


def test_workspace_next_button_executes_bound_command() -> None:
    registry = CommandRegistry()
    registry.register(
        "/hello-world:next",
        description="Advance hello-world demo step",
        handler=lambda _app, _args: "advanced demo step",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.render_workspace_markdown(
                title="Hello-World Demo Workspace",
                markdown="# Demo",
                next_command="/hello-world:next",
            )
            await pilot.pause()
            await pilot.click("#workspace-next")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "advanced demo step"

    asyncio.run(_scenario())


def test_login_screen_submission_executes_auth_login_command() -> None:
    registry = CommandRegistry()
    calls: list[tuple[str, str | None]] = []

    class _RuntimeStub:
        def unlock_master_key(self, master_key: str, confirmation: str | None) -> str:
            calls.append((master_key, confirmation))
            return f"login accepted: {master_key}"

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        app.runtime = _RuntimeStub()  # type: ignore[attr-defined]
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_login_page(requires_confirmation=False)
            await pilot.pause()
            await pilot.click("#login-page-key")
            await pilot.press("t", "e", "s", "t", "enter")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "login accepted: test"
            assert calls == [("test", None)]

    asyncio.run(_scenario())


def test_dropdown_navigation_supports_more_commands_than_visible_rows():
    registry = CommandRegistry()
    for index in range(6):
        registry.register(
            f"/cmd{index}",
            description=f"Command {index}",
            handler=lambda _app, _args, i=index: f"ran /cmd{i}",
            allow_when_locked=True,
        )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), command_suggestion_rows=5)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/")
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert "(1/7)" in command_center.suggestion_text

            await pilot.press("down", "down", "down", "down", "down", "down")
            await pilot.pause()

            assert "(7/7)" in command_center.suggestion_text
            assert ">> /cmd5 : Command 5" in command_center.suggestion_text
            assert command_center.selected_command == "/cmd5"

            footer = app.query_one("#footer", FooterWidget)
            assert footer.message != "ran /cmd5"

            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one("#command-input").value == "/cmd5 "
            assert command_center.suggestions_visible is False

            await pilot.press("enter")
            await pilot.pause()
            assert footer.message == "ran /cmd5"
            assert app.query_one("#command-input").value == ""

    asyncio.run(_scenario())


def test_arrow_navigation_reveals_and_scrolls_suggestions_without_click():
    registry = CommandRegistry()
    for index in range(8):
        registry.register(
            f"/cmd{index}",
            description=f"Command {index}",
            handler=lambda _app, _args, i=index: f"ran /cmd{i}",
            allow_when_locked=True,
        )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), command_suggestion_rows=4)
        async with app.run_test() as pilot:
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.suggestion_text == ""

            await pilot.press("down", "down", "down", "down", "down")
            await pilot.pause()

            assert command_center.suggestions_visible is True
            assert "(6/9)" in command_center.suggestion_text
            assert ">> /cmd4 : Command 4" in command_center.suggestion_text

    asyncio.run(_scenario())


def test_clicking_suggestion_populates_command_input():
    registry = CommandRegistry()
    registry.register(
        "/extension:install",
        description="Record extension source for installation",
        handler=lambda _app, _args: "ok",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/", "e", "x")
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert "/extension:install" in command_center.suggestion_text

            suggestions = app.query_one("#command-suggestions")
            command_center.on_click(
                SimpleNamespace(widget=suggestions, y=int(suggestions.region.y))
            )
            await pilot.pause()

            assert app.query_one("#command-input").value.startswith("/extension:install")

    asyncio.run(_scenario())


def test_extension_install_local_path_autocomplete_prefers_directories(tmp_path, monkeypatch):
    registry = CommandRegistry()
    registry.register(
        "/extension:install",
        description="Record extension source for installation",
        handler=lambda _app, _args: "ok",
        allow_when_locked=True,
    )

    (tmp_path / "demo-dir").mkdir()
    (tmp_path / "demo-wheel.whl").write_text("placeholder", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press(*list("/extension:install local:de"))
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.suggestions_visible is True
            assert "/extension:install local:demo-dir/" in command_center.suggestion_text
            assert "/extension:install local:demo-wheel.whl" in command_center.suggestion_text

            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one("#command-input").value == "/extension:install local:demo-dir/"
            assert app.query_one("#command-input", Input).cursor_position == len(
                app.query_one("#command-input").value
            )

    asyncio.run(_scenario())


def test_extension_install_local_path_autocomplete_stops_after_trailing_space(
    tmp_path,
    monkeypatch,
):
    registry = CommandRegistry()
    registry.register(
        "/extension:install",
        description="Record extension source for installation",
        handler=lambda _app, _args: "ok",
        allow_when_locked=True,
    )

    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press(*list("/extension:install local:demo-dir/ "))
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.suggestions_visible is False
            assert command_center.suggestion_text == ""

    asyncio.run(_scenario())


def test_slash_immediately_reveals_suggestions_and_enter_executes() -> None:
    registry = CommandRegistry()
    registry.register(
        "/ping",
        description="Ping command",
        handler=lambda _app, _args: "pong",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.query_one("#command-input").focus()
            await pilot.pause()

            await pilot.press("/", "p", "i", "n", "g")
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.suggestions_visible is True
            assert "/ping : Ping command" in command_center.suggestion_text

            await pilot.press("enter")
            await pilot.pause()

            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "pong"
            assert app.query_one("#command-input").value == ""

    asyncio.run(_scenario())


def test_selected_suggestion_hides_dropdown_until_next_slash_trigger() -> None:
    registry = CommandRegistry()
    registry.register(
        "/ping",
        description="Ping command",
        handler=lambda _app, _args: "pong",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.query_one("#command-input").focus()
            await pilot.pause()

            await pilot.press("/", "p")
            await pilot.pause()

            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.suggestions_visible is True

            await pilot.press("enter")
            await pilot.pause()

            assert command_center.suggestions_visible is False
            assert app.query_one("#command-input").value.startswith("/ping")

            await pilot.press("a")
            await pilot.pause()
            assert command_center.suggestions_visible is False

            command_center.clear_command()
            await pilot.pause()
            await pilot.press("/")
            await pilot.pause()
            assert command_center.suggestions_visible is True

    asyncio.run(_scenario())


def test_enter_executes_selected_command_with_existing_args():
    registry = CommandRegistry()
    registry.register(
        "/extension:install",
        description="Record extension source for installation",
        handler=lambda _app, args: f"installed: {args[0] if args else '<missing>'}",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        source = "examples/extensions/component-playground"
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press(*list(f"/extension:install {source}"), "enter")
            await pilot.pause()

            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == f"installed: {source}"

    asyncio.run(_scenario())


def test_command_center_height_expands_and_collapses_with_matches() -> None:
    registry = CommandRegistry()
    registry.register(
        "/ping",
        description="Ping command",
        handler=lambda _app, _args: "pong",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            command_center = app.query_one("#command-center", CommandCenterWidget)
            base_height = int(command_center.styles.height.value)

            await pilot.click("#command-input")
            await pilot.press("/")
            await pilot.pause()

            expanded_height = int(command_center.styles.height.value)
            assert command_center.suggestions_visible is True
            assert expanded_height > base_height

            await pilot.press("z")
            await pilot.pause()

            collapsed_height = int(command_center.styles.height.value)
            assert command_center.suggestions_visible is False
            assert collapsed_height == base_height

    asyncio.run(_scenario())


def test_help_breadcrumb_supports_back_key_hints_and_mouse_navigation(tmp_path):
    root_markdown = "# Root Help\n\n[Open Child](child.md)"
    (tmp_path / "child.md").write_text("# Child Help\n\nDetails", encoding="utf-8")

    registry = CommandRegistry()
    registry.register("/status", description="Show runtime status", allow_when_locked=True)

    async def _scenario() -> None:
        app = TuiApp(
            registry,
            EventBus(),
            footer_rows=1,
            help_markdown=root_markdown,
            help_base_dir=tmp_path,
        )
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("?", "enter")
            await pilot.pause()

            assert isinstance(app.screen, CommandHelpScreen)
            hint = app.screen.query_one("#help-popup-hint")
            assert "Back:" in str(hint.render())

            app.screen.on_markdown_link_clicked(SimpleNamespace(href="child.md"))
            await pilot.pause()
            assert "# Child Help" in app.screen.body_text

            await pilot.press("backspace")
            await pilot.pause()
            assert "# Root Help" in app.screen.body_text

            app.screen.on_markdown_link_clicked(SimpleNamespace(href="child.md"))
            await pilot.pause()
            app.screen.on_breadcrumb_segment_selected(
                SimpleNamespace(
                    breadcrumb_id="help-popup-breadcrumb",
                    index=1,
                    payload=None,
                )
            )
            await pilot.pause()

            assert "# Root Help" in app.screen.body_text

    asyncio.run(_scenario())


def test_question_help_and_command_manual_open_searchable_popup():
    registry = CommandRegistry()
    registry.register(
        "/cancel",
        description="Cancels the active workflow",
        handler=lambda _app, _args: "cancel acknowledged",
        allow_when_locked=True,
        man_page=("# /cancel\n\n## Synopsis\n\n`/cancel`\n"),
    )

    async def _scenario() -> None:
        app = TuiApp(
            registry,
            EventBus(),
            footer_rows=1,
            help_markdown="# BRAVE TUI Help\n\n## Plugin Installation\n\nUse /help",
        )
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("?", "enter")

            await pilot.pause()
            assert isinstance(app.screen, CommandHelpScreen)

            await pilot.click("#help-popup-search")
            await pilot.press("p", "l", "u", "g", "i", "n")
            await pilot.pause()
            assert "Plugin Installation" in app.screen.body_text

            await pilot.press("escape")
            await pilot.pause()
            await pilot.click("#command-input")
            await pilot.press("/", "c", "a", "n", "c", "e", "l", ":", "?", "enter")
            await pilot.pause()
            assert isinstance(app.screen, CommandHelpScreen)
            assert "# /cancel" in app.screen.body_text
            assert "/cancel" in app.screen.body_text

    asyncio.run(_scenario())


def test_extensions_page_table_selection_opens_settings_command():
    registry = CommandRegistry()
    registry.register(
        "/extension:settings",
        handler=lambda _app, args: f"settings opened: {args[0] if args else '<missing>'}",
        allow_when_locked=True,
    )

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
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


class _RegistryServices:
    """Minimal engine service registry stub exposing the extension registry."""

    def __init__(self, registry) -> None:
        self._registry = registry

    def __contains__(self, key: str) -> bool:
        return key == "engine.registry"

    def get(self, key: str):
        if key != "engine.registry":
            raise KeyError(key)
        return self._registry


def test_extensions_page_single_click_on_row_opens_settings_command(tmp_path):
    ext_root = tmp_path / "extensions"
    manifests: dict[str, object] = {}
    for name, version in (("alpha", "1.0"), ("beta", "2.0")):
        folder = ext_root / name
        folder.mkdir(parents=True)
        (folder / "config.yaml").write_text("retries: 3\n")
        manifests[name] = SimpleNamespace(
            name=name,
            version=version,
            entry_point=f"{name}_ext:{name.title()}Extension",
            source_path=str(folder / "extension.yaml"),
        )

    registry = SimpleNamespace(
        names=list(manifests),
        has=lambda name: name in manifests,
        get=manifests.__getitem__,
    )
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime.bind_services(_RegistryServices(registry))
    app = runtime.create_app()

    async def _scenario() -> None:
        async with app.run_test(size=(90, 26)) as pilot:
            await pilot.pause()
            entries = [
                {
                    "name": name,
                    "version": version,
                    "description": f"{name} extension",
                    "entry_point": str(manifests[name].entry_point),
                }
                for name, version in (("alpha", "1.0"), ("beta", "2.0"))
            ]
            app.open_extensions_page(entries=entries, sources=[])
            await pilot.pause()

            table = app.screen.query_one("#extensions-table")
            table.focus()
            await pilot.press("down")
            await pilot.press("enter")
            await pilot.pause()

            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "settings opened: beta"
            settings_screens = [
                screen
                for screen in app._screen_stack
                if isinstance(screen, ExtensionSettingsScreen)  # noqa: E501
            ]
            assert len(settings_screens) == 1 and isinstance(app.screen, ExtensionSettingsScreen)

    asyncio.run(_scenario())


def test_auth_device_popup_supports_copy_and_cancel():
    import threading

    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            cancel_event = threading.Event()
            app.open_auth_device_popup(
                "Auth Device Code",
                "Use code ABCD-1234 and visit https://example.com/device",
                cancel_event,
                user_code="ABCD-1234",
                verification_url="https://example.com/device",
            )
            await pilot.pause()

            await pilot.press("c")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "copied device code"

            await pilot.press("u")
            await pilot.pause()
            assert footer.message == "copied verification URL"

            await pilot.press("x")
            await pilot.pause()
            assert cancel_event.is_set() is True
            assert footer.message == "auth flow cancellation requested"

    asyncio.run(_scenario())


def test_auth_popups_are_workspace_bounded() -> None:
    import threading

    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test(size=(90, 30)) as pilot:
            await pilot.pause()
            workspace_region = app.query_one("#workspace").region

            cancel_event = threading.Event()
            app.open_auth_device_popup(
                "Auth Device Code",
                "Use device flow",
                cancel_event,
                user_code="ABCD-1234",
                verification_url="https://example.com/device",
            )
            await pilot.pause()
            device_popup_region = app.screen.query_one("#auth-device-popup").region
            assert device_popup_region.y >= workspace_region.y
            assert device_popup_region.y + device_popup_region.height <= (
                workspace_region.y + workspace_region.height
            )
            app.screen.dismiss(None)
            await pilot.pause()

            result_holder: dict[str, str] = {}
            done_event = threading.Event()
            app.open_auth_credentials_popup(
                provider="lcap",
                default_auth_type="bearer",
                message="Provide bearer token",
                result_holder=result_holder,
                done_event=done_event,
            )
            await pilot.pause()
            credentials_popup_region = app.screen.query_one("#auth-mode-popup").region
            assert credentials_popup_region.y >= workspace_region.y
            assert credentials_popup_region.y + credentials_popup_region.height <= (
                workspace_region.y + workspace_region.height
            )

    asyncio.run(_scenario())


def test_auth_popups_use_bsml_screen_literals() -> None:
    import threading

    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test(size=(90, 30)) as pilot:
            await pilot.pause()
            cancel_event = threading.Event()
            app.open_auth_device_popup(
                "",
                "Use device flow",
                cancel_event,
                user_code="ABCD-1234",
                verification_url="https://example.com/device",
            )
            await pilot.pause()
            hint = app.screen.query_one("#auth-device-popup-hint", Static)
            hint_text = str(hint.content)
            assert "C: copy code" in hint_text
            assert "U: copy URL" in hint_text
            assert "X: cancel" in hint_text
            assert "Esc: close" in hint_text
            app.screen.dismiss(None)
            await pilot.pause()

            result_holder: dict[str, str] = {}
            done_event = threading.Event()
            app.open_auth_credentials_popup(
                provider="lcap",
                default_auth_type="bearer",
                message="Provide bearer token",
                result_holder=result_holder,
                done_event=done_event,
            )
            await pilot.pause()
            token_input = app.screen.query_one("#auth-mode-authorization-header", Input)
            assert token_input.placeholder.endswith(" value")

    asyncio.run(_scenario())


def test_app_locked_mode_blocks_non_whitelisted_commands():
    registry = CommandRegistry()
    registry.register("/custom", handler=lambda _app, _args: "ran", allow_when_locked=False)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_locked_mode(True)
            await pilot.click("#command-input")
            await pilot.press("/", "c", "u", "s", "t", "o", "m", "enter")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert "blocked in locked mode" in footer.message

    asyncio.run(_scenario())
