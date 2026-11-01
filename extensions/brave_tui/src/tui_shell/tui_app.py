"""Textual app composition root for the Story 010 shell."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from textual.app import App, ComposeResult, ScreenStackError
from textual.css.query import NoMatches
from textual.events import Key, Resize, ScreenResume, ScreenSuspend
from textual.screen import ModalScreen
from textual.widgets import Button, Input, TextArea

from tui_events.event_bus import EventBus
from tui_models.footer_icon_contribution import FooterIconContribution
from tui_models.status_contribution import StatusContribution
from tui_shell.command_center import CommandCenterWidget
from tui_shell.command_help_screen import CommandHelpScreen
from tui_shell.input_form_popup_screen import InputFormPopupScreen
from tui_shell.commands import CommandRegistry
from tui_shell.extension_settings_screen import ExtensionSettingsScreen
from tui_shell.extensions_page_screen import ExtensionsPageScreen
from tui_shell.footer import FooterWidget
from tui_shell.header import HeaderWidget
from tui_shell.login_screen import LoginScreen
from tui_shell.notifications_page_screen import NotificationsPageScreen
from tui_shell.logs_page_screen import LogsPageScreen
from tui_shell.tui_workspace import WorkspaceWidget
from tui_runtime_pkg.runtime_log_store import RuntimeLogStore


_log = logging.getLogger(__name__)
_runtime_logs = RuntimeLogStore()
_DEFAULT_KEY_HINTS = "Type / for commands. Enter: run."


class TuiApp(App[None]):
    """Three-layer shell: header, workspace (with command center), footer."""

    BINDINGS = [
        ("f1", "command_help", "Command Help"),
        ("tab", "command_complete", "Command Complete"),
        ("up", "command_prev", "Previous Command"),
        ("down", "command_next", "Next Command"),
    ]

    CSS_PATH = "../tui_dashboard/tui_dashboard.tcss"

    def __init__(
        self,
        command_registry: CommandRegistry,
        event_bus: EventBus,
        header_rows: int = 2,
        footer_rows: int = 3,
        startup_message: str = "",
        command_suggestion_rows: int = 5,
        help_markdown: str = "",
        help_base_dir: Path | None = None,
    ) -> None:
        super().__init__()
        del header_rows, footer_rows
        self.command_registry = command_registry
        self.event_bus = event_bus
        self.command_suggestion_rows = max(1, int(command_suggestion_rows))
        self.startup_message = startup_message.strip()
        self.help_markdown = help_markdown.strip()
        self.help_base_dir = help_base_dir
        self.locked_mode = False
        self.resume_screen = None
        self.notification_overlay_lines: list[str] = []
        self._pending_unread = 0
        self._pending_footer_contributions: list[StatusContribution] = []
        self._pending_footer_runtime_center = ""
        self._pending_footer_key_hints = _DEFAULT_KEY_HINTS
        self._pending_footer_icons: list[FooterIconContribution] = []
        self._workspace_command_center_requested_visible = True
        self._workspace_modal_padding_cache: tuple[int, int, int, int] | None = None
        self._notification_toggle_read = None
        self._notification_action_requested = None
        self._command_center_widget = CommandCenterWidget(
            self.command_registry,
            self.command_suggestion_rows,
        )

    def compose(self) -> ComposeResult:
        yield HeaderWidget()
        yield WorkspaceWidget(self._command_center_widget)
        yield FooterWidget()

    def prime_chrome(
        self,
        unread: int,
        contributions: list[StatusContribution],
        runtime_center: str,
        icons: list[FooterIconContribution] | None = None,
    ) -> None:
        self._pending_unread = max(0, int(unread))
        self._pending_footer_contributions = list(contributions)
        self._pending_footer_runtime_center = runtime_center
        self._pending_footer_icons = list(icons or [])

    def on_mount(self) -> None:
        # Account for top+bottom border rows to avoid clipping text content.
        self.query_one("#header").styles.height = 4
        self.query_one("#footer").styles.height = 5
        self.query_one("#command-center", CommandCenterWidget).update_completions("")
        self.query_one("#command-input", Input).focus()
        self.set_unread_count(self._pending_unread)
        self.set_footer_contributions(self._pending_footer_contributions)
        self.set_footer_icons(self._pending_footer_icons)
        self.set_footer_runtime_center(self._pending_footer_runtime_center)
        self._workspace_modal_padding_cache = self._workspace_modal_padding()
        if self.startup_message:
            self.query_one("#footer", FooterWidget).set_message(self.startup_message)
        self._sync_workspace_modal_chrome()

    def on_screen_suspend(self, _event: ScreenSuspend) -> None:
        self._sync_workspace_modal_chrome()

    def on_screen_resume(self, _event: ScreenResume) -> None:
        modal = self._top_workspace_modal()
        if modal is not None:
            self._fit_workspace_modal_bounds(modal)
        self._sync_workspace_modal_chrome()

    def on_resize(self, _event: Resize) -> None:
        self._workspace_modal_padding_cache = self._workspace_modal_padding()
        modal = self._top_workspace_modal()
        if modal is not None:
            self._fit_workspace_modal_bounds(modal)

    def on_key(self, event: Key) -> None:
        if self._handle_editable_clipboard_shortcuts(event):
            return

        focused = self.focused
        if event.key.lower() in {"p", "n"} and not isinstance(focused, Input):
            if event.key.lower() == "p":
                self.action_workspace_prev()
            else:
                self.action_workspace_next()
            event.prevent_default()
            event.stop()
            return

        if not isinstance(focused, Input) or focused.id != "command-input":
            return

        if event.key == "tab":
            self.action_command_complete()
            event.prevent_default()
            event.stop()
            return

        if event.key == "up":
            self.action_command_prev()
            event.prevent_default()
            event.stop()
            return

        if event.key == "down":
            self.action_command_next()
            event.prevent_default()
            event.stop()
            return

        if event.key == "escape":
            center = self.query_one("#command-center", CommandCenterWidget)
            center.hide_suggestions()
            self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            event.prevent_default()
            event.stop()

    def _handle_editable_clipboard_shortcuts(self, event: Key) -> bool:
        action_by_key = {
            "ctrl+c": "copy",
            "ctrl+x": "cut",
            "ctrl+v": "paste",
            "super+c": "copy",
            "super+x": "cut",
            "super+v": "paste",
            "shift+insert": "paste",
        }
        action_name = action_by_key.get(event.key.lower())
        if action_name is None:
            return False

        focused = self.focused
        if not isinstance(focused, (Input, TextArea)):
            return False

        action = getattr(focused, f"action_{action_name}", None)
        if not callable(action):
            return False

        action()
        event.prevent_default()
        event.stop()
        return True

    def on_header_widget_unread_clicked(self, _event: HeaderWidget.UnreadClicked) -> None:
        self.execute_command("/notifications", clear_after=False)

    def on_workspace_widget_next_requested(self, event: WorkspaceWidget.NextRequested) -> None:
        self._execute_workspace_command(event.command)

    def on_workspace_widget_previous_requested(
        self,
        event: WorkspaceWidget.PreviousRequested,
    ) -> None:
        self._execute_workspace_command(event.command)

    def on_workspace_widget_section_action_requested(
        self,
        event: WorkspaceWidget.SectionActionRequested,
    ) -> None:
        self._execute_workspace_command(event.command)

    def on_extensions_page_screen_extension_selected(
        self,
        event: ExtensionsPageScreen.ExtensionSelected,
    ) -> None:
        self.execute_command(f"/extension:settings {event.extension_name}", clear_after=False)

    def on_extension_settings_screen_setting_updated(
        self,
        event: ExtensionSettingsScreen.SettingUpdated,
    ) -> None:
        runtime = getattr(self, "runtime", None)
        save_setting = getattr(runtime, "save_extension_setting", None)
        if callable(save_setting):
            message = save_setting(
                extension_name=event.extension_name,
                key=event.key,
                value=event.value,
                defer_reload=True,
            )
        else:
            payload = json.dumps(event.value, ensure_ascii=True)
            message = self.command_registry.execute(
                command="/extension:set",
                app=self,
                args=[event.extension_name, event.key, payload],
                locked_mode=self.locked_mode,
            )
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def on_extension_settings_screen_setting_reset(
        self,
        event: ExtensionSettingsScreen.SettingReset,
    ) -> None:
        runtime = getattr(self, "runtime", None)
        reset_setting = getattr(runtime, "reset_extension_setting", None)
        if callable(reset_setting):
            message = reset_setting(
                extension_name=event.extension_name,
                key=event.key,
                defer_reload=True,
            )
        else:
            message = self.command_registry.execute(
                command="/extension:reset",
                app=self,
                args=[event.extension_name, event.key],
                locked_mode=self.locked_mode,
            )
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def on_extension_settings_screen_session_closed(
        self,
        event: ExtensionSettingsScreen.SessionClosed,
    ) -> None:
        if not event.dirty:
            return
        runtime = getattr(self, "runtime", None)
        finalize = getattr(runtime, "finalize_settings_changes", None)
        if not callable(finalize):
            return
        message = finalize()
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def on_login_screen_submitted(self, event: LoginScreen.Submitted) -> None:
        runtime = getattr(self, "runtime", None)
        unlock = getattr(runtime, "unlock_master_key", None)
        if not callable(unlock):
            self.set_footer_message("secrets service unavailable")
            return
        message = unlock(event.master_key, event.confirmation)
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def on_notifications_page_screen_read_toggled(
        self,
        event: NotificationsPageScreen.ReadToggled,
    ) -> None:
        callback = self._notification_toggle_read
        if not callable(callback):
            return
        changed = bool(callback(event.notification_id, event.read))
        if changed:
            state = "read" if event.read else "unread"
            self.set_footer_message(f"notification marked {state}")

    def on_notifications_page_screen_action_requested(
        self,
        event: NotificationsPageScreen.ActionRequested,
    ) -> None:
        callback = self._notification_action_requested
        if not callable(callback):
            return
        message = callback(event.command)
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def set_locked_mode(self, locked_mode: bool) -> None:
        self.locked_mode = bool(locked_mode)
        command_center = self.query_one("#command-center", CommandCenterWidget)
        command_center.set_locked_mode(self.locked_mode)

    def set_unread_count(self, unread: int) -> None:
        self._pending_unread = max(0, int(unread))
        if self.is_mounted:
            self.query_one("#header", HeaderWidget).set_unread(self._pending_unread)

    def set_footer_contributions(self, contributions: list[StatusContribution]) -> None:
        self._pending_footer_contributions = list(contributions)
        if self.is_mounted:
            self.query_one("#footer", FooterWidget).set_contributions(contributions)

    def set_footer_runtime_center(self, text: str) -> None:
        self._pending_footer_runtime_center = text
        if self.is_mounted:
            self.query_one("#footer", FooterWidget).set_runtime_center(text)

    def set_footer_icons(self, icons: list[FooterIconContribution]) -> None:
        self._pending_footer_icons = list(icons)
        if self.is_mounted:
            self.query_one("#footer", FooterWidget).set_icons(icons)

    def set_footer_key_hints(self, text: str) -> None:
        self._pending_footer_key_hints = text
        if self.is_mounted:
            self.query_one("#footer", FooterWidget).set_key_hints(text)

    def set_footer_message(self, text: str) -> None:
        message = str(text).strip()
        if self.is_mounted:
            try:
                self.query_one("#footer", FooterWidget).set_message(message)
            except (ScreenStackError, NoMatches):
                pass
        if message:
            status_message = f"footer status: {message}"
            _runtime_logs.append_runtime_entry(
                logger="brave.tui.footer",
                level="INFO",
                message=status_message,
            )
            _log.debug(status_message)

    def render_extension_json(
        self,
        title: str,
        payload: dict[str, object],
        tree_root: str = "attributes",
    ) -> None:
        self._workspace_widget().show_json_document(
            title=title,
            payload=payload,
            tree_root=tree_root,
        )

    def render_workspace_markdown(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._workspace_widget().show_markdown_page(
            title=title,
            markdown=markdown,
            previous_command=previous_command,
            next_command=next_command,
        )

    def render_workspace_layout(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._workspace_widget().show_layout_page(
            title=title,
            layout=layout,
            previous_command=previous_command,
            next_command=next_command,
        )

    def _execute_workspace_command(self, command: str) -> None:
        normalized = str(command or "").strip()
        if normalized:
            self.execute_command(normalized, clear_after=False)

    def _workspace_widget(self) -> WorkspaceWidget:
        return self.query_one("#workspace", WorkspaceWidget)

    def action_command_complete(self) -> None:
        if not self.is_mounted:
            return
        center = self.query_one("#command-center", CommandCenterWidget)
        if center.suggestions_visible:
            selected = center.move_selection(1)
            self._set_quick_help_for_command(selected)
            return

        center.reveal_suggestions()
        selected = center.selected_command
        if selected is None:
            suggestions = self.command_registry.complete(
                query=center.command_value,
                locked_mode=self.locked_mode,
                limit=1,
            )
            selected = suggestions[0] if suggestions else None
        if selected is None:
            center.hide_suggestions()
            self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            return
        self._set_quick_help_for_command(selected)

    def action_command_prev(self) -> None:
        if not self.is_mounted:
            return
        center = self.query_one("#command-center", CommandCenterWidget)
        selected = center.move_selection(-1)
        self._set_quick_help_for_command(selected)

    def action_command_next(self) -> None:
        if not self.is_mounted:
            return
        center = self.query_one("#command-center", CommandCenterWidget)
        selected = center.move_selection(1)
        self._set_quick_help_for_command(selected)

    def action_command_help(self) -> None:
        self._open_general_help()

    def action_workspace_prev(self) -> None:
        if not self.is_mounted:
            return
        workspace = self.query_one("#workspace", WorkspaceWidget)
        prev_button = workspace.query_one("#workspace-prev", Button)
        if not getattr(prev_button, "display", False):
            return
        prev_button.press()

    def action_workspace_next(self) -> None:
        if not self.is_mounted:
            return
        workspace = self.query_one("#workspace", WorkspaceWidget)
        next_button = workspace.query_one("#workspace-next", Button)
        if not getattr(next_button, "display", False):
            return
        next_button.press()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "command-input":
            return

        center = self.query_one("#command-center", CommandCenterWidget)
        if center.arm_enter_submission():
            self._set_quick_help_for_command(center.selected_command)
            return

        self.execute_command(event.value, clear_after=True)

    def execute_command(self, raw: str, clear_after: bool = True) -> None:
        raw = raw.strip()
        if not raw:
            return

        try:
            if raw == "?":
                self._open_general_help()
                self.set_footer_message("help opened")
                return
            if raw.endswith(":?"):
                self._open_command_help(raw[:-2])
                return

            chunks = raw.split()
            command = chunks[0]
            if not command.startswith("/"):
                command = f"/{command}"
            args = chunks[1:]
            message = self.command_registry.execute(
                command=command,
                app=self,
                args=args,
                locked_mode=self.locked_mode,
            )
            if isinstance(message, str) and message.strip():
                self.set_footer_message(message)
        except KeyError:
            self.set_footer_message(f"unknown command: {raw}")
        except PermissionError:
            self.set_footer_message(f"blocked in locked mode: {raw}")
        finally:
            if clear_after:
                center = self.query_one("#command-center", CommandCenterWidget)
                center.clear_command()
                self.set_footer_key_hints(_DEFAULT_KEY_HINTS)

    def _set_quick_help_for_command(self, command_value: str | None) -> None:
        if not command_value:
            self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            return
        command = str(command_value).strip().split()[0]
        if command.endswith(":?"):
            command = command[:-2]
        if not command.startswith("/"):
            command = f"/{command}"
        try:
            description = self.command_registry.describe(command) or ""
        except KeyError:
            self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            return
        if not description:
            self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            return
        self.set_footer_key_hints(f"{command}: {description}")

    def show_markdown_popup(
        self,
        title: str,
        markdown: str,
        base_dir: Path | None = None,
    ) -> None:
        self._push_workspace_modal(CommandHelpScreen(title, markdown, base_dir=base_dir))

    def open_extensions_page(
        self,
        entries: list[dict[str, str]],
        sources: list[str],
    ) -> None:
        self._push_workspace_modal(ExtensionsPageScreen(entries, sources))

    def open_extension_settings_page(
        self,
        extension_name: str,
        version: str,
        entry_point: str,
        defaults: dict[str, object],
        overrides: dict[str, object],
        descriptions: dict[str, str],
    ) -> None:
        self._push_workspace_modal(
            ExtensionSettingsScreen(
                extension_name=extension_name,
                version=version,
                entry_point=entry_point,
                defaults=defaults,
                overrides=overrides,
                descriptions=descriptions,
            )
        )

    def open_login_page(self, requires_confirmation: bool) -> None:
        if self.has_screen("login-page"):
            return
        self._push_workspace_modal(LoginScreen(requires_confirmation=requires_confirmation))

    def has_screen(self, screen_id: str) -> bool:
        for screen in reversed(list(self._screen_stack)):
            if getattr(screen, "id", "") == screen_id:
                return True
        return False

    def open_notifications_page(
        self,
        entries: list[dict[str, object]],
        on_toggle_read=None,
        on_action_requested=None,
    ) -> None:
        self._notification_toggle_read = on_toggle_read
        self._notification_action_requested = on_action_requested
        self._open_workspace_activity_modal(NotificationsPageScreen(entries))

    def open_logs_page(self, entries: list[dict[str, str]], detail_loader=None) -> None:
        self._open_workspace_activity_modal(
            LogsPageScreen(entries, detail_loader=detail_loader)
        )

    def clear_workspace(self) -> None:
        self.close_input_form_popup()
        self.close_auth_device_popup()
        self.close_auth_credentials_popup()
        self.query_one("#workspace", WorkspaceWidget).reset_view()

    def _dismiss_workspace_modals(self) -> None:
        for screen in reversed(list(self._screen_stack)):
            if not isinstance(screen, ModalScreen):
                continue
            try:
                screen.dismiss(None)
            except ScreenStackError:
                continue

    def _open_workspace_activity_modal(self, screen) -> None:  # noqa: ANN001
        self._dismiss_workspace_modals()
        self._push_workspace_modal(screen)

    def open_auth_device_popup(
        self,
        title: str,
        message: str,
        cancel_event,
        user_code: str = "",
        verification_url: str = "",
    ) -> None:
        from auth_popup_screens import AuthDevicePopupScreen

        self.close_auth_device_popup()
        self._push_workspace_modal(
            AuthDevicePopupScreen(
                title,
                message,
                cancel_event,
                user_code=user_code,
                verification_url=verification_url,
            )
        )

    def close_auth_device_popup(self) -> None:
        for screen in reversed(list(self._screen_stack)):
            if getattr(screen, "id", "") == "auth-device-popup":
                try:
                    screen.dismiss(None)
                except ScreenStackError:
                    pass
                break
        self._sync_workspace_modal_chrome()

    def open_auth_mode_popup(
        self,
        provider: str,
        auth_type: str,
        message: str,
        result_holder,
        done_event,
    ) -> None:
        from auth_popup_screens import build_auth_mode_popup

        self.close_auth_mode_popup()
        self._push_workspace_modal(
            build_auth_mode_popup(
                auth_type=auth_type,
                provider=provider,
                message=message,
                result_holder=result_holder,
                done_event=done_event,
            )
        )

    def close_auth_mode_popup(self) -> None:
        popup_ids = {
            "auth-basic-popup",
            "auth-personal-access-token-popup",
            "auth-authorization-header-popup",
            "auth-environment-popup",
            "auth-client-credentials-popup",
        }
        for screen in reversed(list(self._screen_stack)):
            if getattr(screen, "id", "") in popup_ids:
                try:
                    screen.dismiss(None)
                except ScreenStackError:
                    pass
                break
        self._sync_workspace_modal_chrome()

    def open_auth_credentials_popup(
        self,
        provider: str,
        default_auth_type: str,
        message: str,
        result_holder,
        done_event,
    ) -> None:
        auth_type = str(default_auth_type or "").strip().lower() or "bearer"
        self.open_auth_mode_popup(
            provider=provider,
            auth_type=auth_type,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def close_auth_credentials_popup(self) -> None:
        self.close_auth_mode_popup()

    def open_input_form_popup(
        self,
        schema: dict[str, object],
        on_done,
        validator=None,
    ) -> None:
        self.close_input_form_popup()
        self._push_workspace_modal(
            InputFormPopupScreen(
                schema=schema,
                validator=validator,
            ),
            callback=on_done,
        )

    def close_input_form_popup(self) -> None:
        for screen in reversed(list(self._screen_stack)):
            if getattr(screen, "id", "") == "input-form-popup":
                try:
                    screen.dismiss(None)
                except ScreenStackError:
                    pass
                break
        self._sync_workspace_modal_chrome()

    def _push_workspace_modal(self, screen, callback=None) -> None:  # noqa: ANN001
        self._set_command_center_visible(False)

        def _on_dismiss(result) -> None:  # noqa: ANN001
            self._sync_workspace_modal_chrome()
            if callable(callback):
                callback(result)

        self.push_screen(screen, callback=_on_dismiss)
        self._fit_workspace_modal_bounds(screen)
        self.call_next(lambda: self._fit_workspace_modal_bounds(screen))
        self.call_after_refresh(lambda: self._fit_workspace_modal_bounds(screen))
        self._sync_workspace_modal_chrome()

    def _workspace_modal_open(self) -> bool:
        return self._top_workspace_modal() is not None

    def _top_workspace_modal(self):
        for screen in reversed(list(self._screen_stack)):
            if isinstance(screen, ModalScreen):
                return screen
        return None

    def _fit_workspace_modal_bounds(self, screen) -> None:  # noqa: ANN001
        if not self.is_mounted:
            return
        styles = getattr(screen, "styles", None)
        if styles is None:
            return
        total_width = int(self.size.width or 0)
        total_height = int(self.size.height or 0)
        if total_width <= 0 or total_height <= 0:
            return
        padding = self._workspace_modal_padding()
        if padding is None:
            return
        top, right, bottom, left = padding
        viewport_width = max(1, total_width - left - right)
        viewport_height = max(1, total_height - top - bottom)
        # Keep modal content constrained to workspace bounds without requiring
        # terminal transparency support.
        styles.padding = (top, right, bottom, left)
        styles.width = "100%"
        styles.height = "100%"
        styles.max_width = viewport_width
        styles.max_height = viewport_height
        styles.align_horizontal = "left"
        styles.align_vertical = "top"
        # Workspace-bounded viewport: keep modal clipped to workspace while
        # allowing internal content overflow to scroll.
        styles.overflow_x = "hidden"
        styles.overflow_y = "auto"

    def _workspace_modal_padding(self) -> tuple[int, int, int, int] | None:
        total_width = int(self.size.width or 0)
        total_height = int(self.size.height or 0)
        if total_width <= 0 or total_height <= 0:
            return None

        try:
            workspace_region = self.query_one("#workspace", WorkspaceWidget).region
            if int(workspace_region.width) > 0 and int(workspace_region.height) > 0:
                top = max(0, int(workspace_region.y))
                left = max(0, int(workspace_region.x))
                right = max(0, total_width - int(workspace_region.x + workspace_region.width))
                bottom = max(0, total_height - int(workspace_region.y + workspace_region.height))
                if top + bottom < total_height and left + right < total_width:
                    padding = (top, right, bottom, left)
                    self._workspace_modal_padding_cache = padding
                    return padding
        except NoMatches:
            pass

        header_region = None
        footer_region = None
        try:
            header_region = self.query_one("#header", HeaderWidget).region
            footer_region = self.query_one("#footer", FooterWidget).region
        except NoMatches:
            return self._workspace_modal_padding_cache

        if int(header_region.height) <= 0 or int(footer_region.height) <= 0:
            return self._workspace_modal_padding_cache

        top = int(header_region.y + header_region.height)
        bottom = max(0, total_height - int(footer_region.y))
        if top + bottom >= total_height:
            return self._workspace_modal_padding_cache

        left = 0
        right = 0
        padding = (top, right, bottom, left)
        self._workspace_modal_padding_cache = padding
        return padding

    def _set_command_center_visible(self, visible: bool) -> None:
        if not self.is_mounted:
            return
        try:
            workspace = self.query_one("#workspace", WorkspaceWidget)
        except NoMatches:
            return
        workspace.set_command_center_visible(bool(visible))
        if visible and not self.locked_mode:
            self.query_one("#command-input", Input).focus()

    def set_workspace_command_center_visible(self, visible: bool) -> None:
        self._workspace_command_center_requested_visible = bool(visible)
        self._sync_workspace_modal_chrome()

    def _sync_workspace_modal_chrome(self) -> None:
        self._set_command_center_visible(
            self._workspace_command_center_requested_visible and not self._workspace_modal_open()
        )
        top_modal = self._top_workspace_modal()
        if top_modal is None:
            return
        self.call_next(lambda: self._fit_workspace_modal_bounds(top_modal))
        self.call_after_refresh(lambda: self._fit_workspace_modal_bounds(top_modal))

    def _open_general_help(self) -> None:
        if self.help_markdown:
            self.show_markdown_popup(
                "BRAVE TUI Help",
                self.help_markdown,
                base_dir=self.help_base_dir,
            )
            return

        commands = self.command_registry.all(locked_mode=self.locked_mode)
        sections = ["# BRAVE TUI Help", "", "## Commands"]
        for name in commands:
            description = self.command_registry.describe(name) or "No description"
            sections.append(f"- `{name}`: {description}")
        self.show_markdown_popup("BRAVE TUI Help", "\n".join(sections), base_dir=self.help_base_dir)

    def _open_command_help(self, command: str) -> None:
        normalized = command.strip()
        if not normalized.startswith("/"):
            normalized = f"/{normalized}"
        footer = self.query_one("#footer", FooterWidget)

        if not self.command_registry.exists(normalized):
            footer.set_message(f"unknown command: {normalized}")
            return

        man_page = self.command_registry.man_page(normalized)
        if not man_page:
            footer.set_message(f"manual missing for {normalized}; extension must register man_page")
            return

        title = f"{normalized} manual"
        self.show_markdown_popup(title, man_page, base_dir=self.help_base_dir)
        footer.set_message(f"manual opened: {normalized}")
