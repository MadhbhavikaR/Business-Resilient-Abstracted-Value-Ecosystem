"""Tests for Textual shell composition and command submission."""

import asyncio
from types import SimpleNamespace

import pytest
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget
from textual.widgets import Input
from textual.widgets import Static

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_command_center_screen import (
    CommandCenterWidget,
)
from brave_tui.tui_dashboard.workspace.components.help.brave_tui_help_screen import CommandHelpScreen
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.settings.brave_tui_settings_screen import (
    ExtensionSettingsScreen,
)
from brave_tui.tui_dashboard.footer.brave_tui_footer_widget import FooterWidget
from brave_tui.tui_dashboard.workspace.components.login.brave_tui_login_screen import LoginScreen
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp, _runtime_logs
from doubles.extensions.brave_tui.generic_modal import _GenericModal
from doubles.extensions.brave_tui.registry_services import _RegistryServices


def test_tui_app_css_path_includes_header_workspace_footer_styles() -> None:
    assert "../header/brave_tui_header.tcss" in TuiApp.CSS_PATH
    assert "./brave_tui_workspace.tcss" in TuiApp.CSS_PATH
    assert "../footer/brave_tui_footer.tcss" in TuiApp.CSS_PATH


def test_command_center_is_docked_to_workspace_bottom() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            workspace = app.query_one("#workspace")
            command_center = app.query_one("#command-center", CommandCenterWidget)
            assert command_center.region.bottom == workspace.content_region.bottom

    asyncio.run(_scenario())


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
                1 for item in _runtime_logs.list_items() if item["message"].startswith("footer status: logs:")
            )
            app.execute_command("/logs")
            await pilot.pause()
            after_count = sum(
                1 for item in _runtime_logs.list_items() if item["message"].startswith("footer status: logs:")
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
    app.on_extension_settings_screen_session_closed(ExtensionSettingsScreen.SessionClosed("auth", dirty=True))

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
                app.set_footer_message("status: resolving versions for 0197213c-70f2-7f79-9385-ec45413cc2da")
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
            assert app.screen.query_one("#brave-tui-login-page-key", Input).value == "master-key"

    asyncio.run(_scenario())


def test_workspace_activity_panels_hide_command_center_and_keep_shell_chrome() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            command_center = app.query_one("#command-center", CommandCenterWidget)
            activity = app.query_one("#workspace-activity")
            header = app.query_one("#header")
            footer = app.query_one("#footer")

            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert app.screen is app.screen_stack[0]
            assert activity.display is True
            assert app.query_one("#workspace").display is True
            assert header.display is True
            assert footer.display is True
            assert command_center.display is False
            panel_region = app.query_one("#logs-page").region
            assert panel_region.y >= header.region.bottom
            assert panel_region.bottom <= footer.region.y
            app.close_workspace_activity()
            await pilot.pause()
            assert activity.display is False
            assert command_center.display is True

            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert activity.display is True
            panel_region = app.query_one("#notifications-page").region
            assert panel_region.y >= header.region.bottom
            assert panel_region.bottom <= footer.region.y
            app.close_workspace_activity()
            await pilot.pause()
            assert activity.display is False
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
                ["local:extensions/brave-auth"],
            )
            await pilot.pause()
            assert command_center.display is False
            assert app.query_one("#workspace-activity").display is True
            assert app.query_one("#extensions-page") is not None
            app.close_workspace_activity()
            await pilot.pause()
            assert app.query_one("#workspace-activity").display is False
            assert command_center.display is True

            app.show_markdown_popup("Help", "# Help")
            await pilot.pause()
            assert command_center.display is False
            assert app.query_one("#workspace-activity").display is True
            workspace_region = app.query_one("#workspace").region
            help_title_region = app.query_one("#help-popup-title").region
            assert help_title_region.y >= workspace_region.y
            assert help_title_region.y + help_title_region.height <= (
                workspace_region.y + workspace_region.height
            )
            app.close_workspace_activity()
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
            assert command_center.display is True
            app.close_input_form_popup()
            await pilot.pause()
            assert command_center.display is True

    asyncio.run(_scenario())


def test_input_form_callback_payload_for_submit_cancel_and_replacement() -> None:
    registry = CommandRegistry()
    schema = {
        "title": "Input",
        "fields": [{"name": "value", "label": "Value", "kind": "text"}],
    }

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            submitted: list[object] = []
            cancelled: list[object] = []
            replaced: list[object] = []

            app.open_input_form_popup(schema=schema, on_done=submitted.append)
            await pilot.pause()
            app.query_one("#input-form-value", Input).focus()
            await pilot.pause()
            await pilot.press("h", "i", "enter")
            await pilot.pause()
            assert submitted == [{"value": "hi"}]

            app.open_input_form_popup(schema=schema, on_done=cancelled.append)
            await pilot.pause()
            app.close_input_form_popup()
            await pilot.pause()
            assert cancelled == [None]

            app.open_input_form_popup(schema=schema, on_done=replaced.append)
            await pilot.pause()
            app.open_logs_page([])
            await pilot.pause()
            assert replaced == [None]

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
            assert app.query_one("#workspace-activity").display is True
            assert app.query_one("#notifications-page") is not None

    asyncio.run(_scenario())


def test_open_notifications_page_replaces_existing_workspace_activity() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert app.query("#logs-page")
            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert app.query("#notifications-page")
            assert not app.query("#logs-page")

    asyncio.run(_scenario())


def test_open_logs_page_replaces_existing_workspace_activity() -> None:
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert app.query("#notifications-page")
            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert app.query("#logs-page")
            assert not app.query("#notifications-page")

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
            app._push_workspace_modal(_GenericModal(id="generic-popup"))
            await pilot.pause()
            assert command_center.display is False
            app.screen.dismiss(None)
            await pilot.pause()
            assert command_center.display is True

    asyncio.run(_scenario())


_SAMPLE_SCREEN_BSML = """<screen id="sample-screen">
  <section id="sample-panel">
    <p id="sample-code">${user_code}</p>
    <p id="sample-hint">C: copy code | X: cancel</p>
    <button id="copy-code">Copy code</button>
    <button id="cancel">Cancel</button>
  </section>
</screen>
"""


def _write_sample_screen(tmp_path) -> str:
    path = tmp_path / "sample.bsml"
    path.write_text(_SAMPLE_SCREEN_BSML, encoding="utf-8")
    return str(path)


def _open_sample_screen(app: TuiApp, bsml_path: str, on_event=None, key_bindings=None) -> None:
    app.open_workspace_screen(
        screen_id="sample-screen",
        bsml_path=bsml_path,
        model={"user_code": "ABCD-1234"},
        on_event=on_event or (lambda _element_id, _payload: None),
        key_bindings=key_bindings or {},
    )


def test_command_center_hides_for_command_popups_and_restores_on_close(tmp_path) -> None:
    registry = CommandRegistry()
    bsml_path = _write_sample_screen(tmp_path)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            command_center = app.query_one("#command-center", CommandCenterWidget)
            sidebar = app.query_one("#session-sidebar")
            app.show_session_sidebar()
            await pilot.pause()
            assert sidebar.display is True
            openers = [
                lambda: app.show_markdown_popup("Help", "# Help"),
                lambda: app.open_notifications_page([]),
                lambda: app.open_extensions_page([], []),
                lambda: app.open_extension_settings_page("demo", "1.0", "demo:Ext", {}, {}, {}),
                lambda: app.open_logs_page([]),
                lambda: _open_sample_screen(app, bsml_path),
            ]
            for open_popup in openers:
                open_popup()
                await pilot.pause()
                assert command_center.display is False
                assert sidebar.display is False
                app.close_workspace_activity(None)
                await pilot.pause()
                assert command_center.display is True
                assert sidebar.display is True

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


def test_bind_workspace_widget_reaches_a_canvas_diagram_element(tmp_path) -> None:
    path = tmp_path / "canvas.bsml"
    path.write_text(
        '<screen id="canvas-screen">\n  <canvas-diagram id="diagram"/>\n</screen>\n', encoding="utf-8"
    )
    bound: list[object] = []

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()

            def _on_event(_element_id: str, payload: dict[str, object]) -> None:
                if payload["event"] != "ready":
                    return
                app.bind_workspace_widget("canvas-screen", "diagram", bound.append)
                with pytest.raises(ValueError, match="fix:"):
                    app.bind_workspace_widget("canvas-screen", "missing", bound.append)

            app.open_workspace_screen(
                screen_id="canvas-screen",
                bsml_path=str(path),
                model={},
                on_event=_on_event,
                key_bindings={},
            )
            for _ in range(20):
                if bound:
                    break
                await pilot.pause()

    asyncio.run(_scenario())

    assert len(bound) == 1
    assert isinstance(bound[0], DiagramCanvasWidget)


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
            await pilot.click("#brave-tui-login-page-key")
            await pilot.press("t", "e", "s", "t", "enter")
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            assert footer.message == "login accepted: test"
            assert calls == [("test", None)]

    asyncio.run(_scenario())


def test_locked_login_popup_stays_open_until_correct_master_key() -> None:
    registry = CommandRegistry()
    attempts: list[str] = []

    class _RuntimeStub:
        def unlock_master_key(self, master_key: str, confirmation: str | None) -> str:
            attempts.append(master_key)
            if master_key != "right":
                return "login failed: wrong master key"
            app.set_locked_mode(False)
            return "master key accepted"

    async def _scenario() -> None:
        nonlocal app
        app = TuiApp(registry, EventBus(), footer_rows=1)
        app.runtime = _RuntimeStub()  # type: ignore[attr-defined]
        async with app.run_test() as pilot:
            await pilot.pause()
            app.set_locked_mode(True)
            app.open_login_page(requires_confirmation=False, locked=True)
            await pilot.pause()
            await pilot.press("b", "escape")
            await pilot.pause()
            assert isinstance(app.screen, LoginScreen)
            app.screen.query_one("#brave-tui-login-page-key", Input).value = ""
            await pilot.click("#brave-tui-login-page-key")
            await pilot.press("w", "r", "o", "n", "g", "enter")
            await pilot.pause()
            assert isinstance(app.screen, LoginScreen)
            assert attempts == ["wrong"]
            await pilot.press("r", "i", "g", "h", "t", "enter")
            await pilot.pause()
            assert not isinstance(app.screen, LoginScreen)
            assert attempts == ["wrong", "right"]

    app: TuiApp | None = None
    asyncio.run(_scenario())


def test_app_runs_master_session_check_on_mount() -> None:
    registry = CommandRegistry()
    checks: list[int] = []

    class _RuntimeStub:
        def check_master_session_state(self) -> None:
            checks.append(1)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        app.runtime = _RuntimeStub()  # type: ignore[attr-defined]
        async with app.run_test() as pilot:
            await pilot.pause()
            assert checks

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
            command_center.on_click(SimpleNamespace(widget=suggestions, y=int(suggestions.region.y)))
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
        app.runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})  # type: ignore[attr-defined]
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

            help_panel = app.query_one(CommandHelpScreen)
            hint = help_panel.query_one("#help-popup-hint")
            assert "Back:" in str(hint.render())

            help_panel.on_markdown_link_clicked(SimpleNamespace(href="child.md"))
            await pilot.pause()
            assert "# Child Help" in help_panel.body_text

            await pilot.press("backspace")
            await pilot.pause()
            assert "# Root Help" in help_panel.body_text

            help_panel.on_markdown_link_clicked(SimpleNamespace(href="child.md"))
            await pilot.pause()
            help_panel.on_breadcrumb_segment_selected(
                SimpleNamespace(
                    breadcrumb_id="help-popup-breadcrumb",
                    index=1,
                    payload=None,
                )
            )
            await pilot.pause()

            assert "# Root Help" in help_panel.body_text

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
            assert app.query_one(CommandHelpScreen) is not None

            await pilot.click("#help-popup-search")
            await pilot.press("p", "l", "u", "g", "i", "n")
            await pilot.pause()
            assert "Plugin Installation" in app.query_one(CommandHelpScreen).body_text

            await pilot.press("escape")
            await pilot.pause()
            assert app.query_one("#workspace-activity").display is False
            await pilot.click("#command-input")
            await pilot.press("/", "c", "a", "n", "c", "e", "l", ":", "?", "enter")
            await pilot.pause()
            help_panel = app.query_one(CommandHelpScreen)
            assert "# /cancel" in help_panel.body_text
            assert "/cancel" in help_panel.body_text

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
            settings_panels = list(app.query(ExtensionSettingsScreen))
            assert len(settings_panels) == 1
            assert app.query_one("#workspace-activity").query(ExtensionSettingsScreen)

    asyncio.run(_scenario())


def test_workspace_screen_forwards_key_bindings_as_button_clicks(tmp_path) -> None:
    registry = CommandRegistry()
    bsml_path = _write_sample_screen(tmp_path)
    events: list[tuple[str, dict[str, object]]] = []

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            _open_sample_screen(
                app,
                bsml_path,
                on_event=lambda element_id, payload: events.append((element_id, payload)),
                key_bindings={"c": "copy-code", "x": "cancel"},
            )
            await pilot.pause()
            await pilot.press("c")
            await pilot.pause()
            await pilot.press("x")
            await pilot.pause()

            clicked = [element_id for element_id, payload in events if payload.get("event") == "click"]
            assert clicked == ["copy-code", "cancel"]

    asyncio.run(_scenario())


def test_workspace_screen_is_bounded_to_workspace(tmp_path) -> None:
    registry = CommandRegistry()
    bsml_path = _write_sample_screen(tmp_path)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test(size=(90, 30)) as pilot:
            await pilot.pause()
            workspace_region = app.query_one("#workspace").region
            _open_sample_screen(app, bsml_path)
            await pilot.pause()
            panel_region = app.query_one("#sample-panel").region
            assert panel_region.y >= workspace_region.y
            assert panel_region.y + panel_region.height <= workspace_region.y + workspace_region.height
            app.close_workspace_activity(None)

    asyncio.run(_scenario())


def test_workspace_screen_renders_model_placeholders(tmp_path) -> None:
    registry = CommandRegistry()
    bsml_path = _write_sample_screen(tmp_path)

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test(size=(90, 30)) as pilot:
            await pilot.pause()
            _open_sample_screen(app, bsml_path)
            await pilot.pause()
            code = app.query_one("#sample-code", Static)
            assert "ABCD-1234" in str(code.content)
            hint = app.query_one("#sample-hint", Static)
            assert "C: copy code" in str(hint.content)
            app.close_workspace_activity(None)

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


def test_input_form_popup_shows_owner_as_workspace_title_until_closed() -> None:
    registry = CommandRegistry()
    schema = {
        "title": "Generate outputs",
        "fields": [{"name": "value", "label": "Value", "kind": "text"}],
    }

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            title = app.query_one("#workspace-title", Static)
            default_title = str(title.render())

            app.open_input_form_popup(schema=schema, on_done=lambda _: None, owner="lcap-sttm")
            await pilot.pause()
            assert str(title.render()) == "lcap-sttm"

            app.close_input_form_popup()
            await pilot.pause()
            assert str(title.render()) == default_title

            app.open_input_form_popup(schema=schema, on_done=lambda _: None)
            await pilot.pause()
            assert str(title.render()) == default_title

            app.close_input_form_popup()
            await pilot.pause()

    asyncio.run(_scenario())
