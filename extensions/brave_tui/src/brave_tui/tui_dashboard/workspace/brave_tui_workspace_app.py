"""Textual app composition root for the Story 010 shell."""

from __future__ import annotations

import json
import logging
from typing import Any
from collections.abc import Callable, Iterable
from functools import partial
from pathlib import Path

from textual.actions import SkipAction
from textual.app import App, ComposeResult, ScreenStackError, SystemCommand
from textual.containers import Horizontal
from textual.css.query import NoMatches
from textual.events import Key, ScreenResume, ScreenSuspend
from textual.screen import ModalScreen, Screen
from textual.widget import Widget
from textual.widgets import Button, Input, TextArea

from brave.startup_banner import load_banner
from brave_tui_sdk.app.bsml_widget import BsmlWidget
from brave_tui.tui_control.brave_tui_control_server import TuiControlServer
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_dashboard.footer.brave_tui_footer_text_service import FooterTextService
from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_clipboard import (
    write_system_clipboard,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_copy_button import (
    COPIED_MESSAGE,
    FALLBACK_MESSAGE,
    NO_OUTPUT_TO_COPY_MESSAGE,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_live_terminal_session import (
    LiveTerminalSession,
)
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_command_center_screen import (
    CommandCenterWidget,
)
from brave_tui.tui_dashboard.workspace.components.command_center.brave_tui_markdown_editor_screen import (
    MarkdownEditorScreen,
)
from brave_tui.tui_dashboard.workspace.components.help.brave_tui_help_screen import CommandHelpScreen
from brave_tui.tui_dashboard.workspace.components.input_form.brave_tui_input_form_screen import (
    InputFormPopupScreen,
)
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.components.settings.brave_tui_settings_screen import (
    ExtensionSettingsScreen,
)
from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_screen import (
    ExtensionsPageScreen,
)
from brave_tui.tui_dashboard.footer.brave_tui_footer_widget import FooterWidget
from brave_tui.tui_dashboard.header.brave_tui_header_widget import HeaderWidget
from brave_tui.tui_dashboard.workspace.components.notifications.brave_tui_notifications_screen import (
    NotificationsPageScreen,
)
from brave_tui.tui_dashboard.workspace.components.logs.brave_tui_logs_screen import LogsPageScreen
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_source import (
    SessionSidebarSource,
)
from brave_tui.tui_dashboard.workspace.components.session_sidebar.brave_tui_session_sidebar_widget import (
    SessionSidebarWidget,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_bsml_screen import (
    BraveTuiWorkspaceBsmlScreen,
)
from brave_tui.tui_dashboard.workspace.brave_tui_region_manifest_service import RegionManifestService
from brave_tui.tui_dashboard.brave_tui_screen_contract_service import (
    required_screen_format,
    required_screen_text,
)
from brave_tui.tui_runtime_pkg.brave_tui_runtime_log_store import RuntimeLogStore
from brave_tui.tui_runtime_pkg.brave_tui_session_controller import SessionController


_log = logging.getLogger(__name__)
_runtime_logs = RuntimeLogStore()
_DEFAULT_KEY_HINTS = FooterTextService().default_key_hints()
COMMAND_PALETTE_LOCKED_MESSAGE = "Unlock the master key to use the command palette."
_MODAL_SUSPEND_REASON = "modal"
_PAGE_SUSPEND_REASON = "page"
_ACTIVITY_SUSPEND_REASON = "activity"
# Sidebar shortcuts that the command input does not use. Forwarded while the input has focus.
SIDEBAR_GLOBAL_KEYS = frozenset({"f2", "ctrl+d"})
# Workspace activity popups that hide the command center while open.
_COMMAND_CENTER_HIDING_PANEL_IDS = frozenset(
    {
        "help-popup",
        "notifications-page",
        "extensions-page",
        "extension-settings-page",
        "logs-page",
    }
)


def _find_inline_prefix(raw: str, prefix: str) -> int | None:
    """Return the index of the first ``prefix`` that follows whitespace, or ``None``.

    A doubled prefix such as ``!!`` is skipped, so ``!`` never matches inside ``!!``.
    """
    start = raw.find(prefix, 1)
    while start != -1:
        after = start + len(prefix)
        follows_space = raw[start - 1].isspace()
        doubled = raw.startswith(prefix, after)
        if follows_space and not doubled:
            return start
        start = raw.find(prefix, start + 1)
    return None


class TuiApp(App[None]):
    """Three-layer shell: header, workspace (with command center), footer."""

    BINDINGS = [
        ("f1", "command_help", "Command Help"),
        ("tab", "command_complete", "Command Complete"),
        ("up", "command_prev", "Previous Command"),
        ("down", "command_next", "Next Command"),
        ("ctrl+o", "toggle_bottom_panel", "Expand Output"),
        ("ctrl+y", "copy_bottom_panel", "Copy Output"),
        ("ctrl+r", "toggle_session_sidebar", "Sessions"),
        ("ctrl+e", "prompt_editor", "Prompt Editor"),
    ]

    CSS_PATH = [
        "../header/brave_tui_header.tcss",
        "./brave_tui_workspace.tcss",
        "../footer/brave_tui_footer.tcss",
    ]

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
        control_socket_path: Path | None = None,
    ) -> None:
        super().__init__()
        del header_rows, footer_rows
        self.command_registry = command_registry
        self.event_bus = event_bus
        self.command_suggestion_rows = max(1, int(command_suggestion_rows))
        self.startup_message = startup_message.strip()
        self.help_markdown = help_markdown.strip()
        self.help_base_dir = help_base_dir
        self._control_socket_path = control_socket_path
        self.locked_mode = False
        self._master_locked = False
        self._workflow_locked = False
        self._command_center_prefix: str | None = None
        self.notification_overlay_lines: list[str] = []
        self._pending_unread = 0
        self._pending_footer_contributions: list[StatusContribution] = []
        self._pending_footer_runtime_center = ""
        self._pending_footer_key_hints = _DEFAULT_KEY_HINTS
        self._pending_footer_icons: list[FooterIconContribution] = []
        self._workspace_command_center_requested_visible = True
        self._input_prefix_handlers: dict[str, Callable[[object, str], None]] = {}
        self._inline_prefix_handlers: dict[str, Callable[[object, str, int], None]] = {}
        self._activity_panel: Widget | None = None
        self._activity_callback: Callable[[object], None] | None = None
        self._notification_toggle_read = None
        self._notification_action_requested = None
        self.session_listener: SessionController | None = None
        self._command_center_widget = CommandCenterWidget(
            self.command_registry,
            self.command_suggestion_rows,
        )
        # Held directly so the final autosave on unmount still reaches the widget
        # after the screen has detached it from the DOM.
        self._workspace_widget_ref = WorkspaceWidget(self._command_center_widget)
        self._session_sidebar = SessionSidebarWidget()
        self._session_sidebar_suppressed = False
        self._session_sidebar_restore = False

    def compose(self) -> ComposeResult:
        yield HeaderWidget()
        with Horizontal(id="main-body"):
            yield self._workspace_widget_ref
            yield self._session_sidebar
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
        self._apply_region_manifest_v3()
        if self._control_socket_path is not None:
            self.run_worker(
                TuiControlServer(self, self._control_socket_path).serve(),
                name="tui-control",
                exit_on_error=False,
            )
        for banner_line in load_banner():
            _runtime_logs.append_runtime_entry("brave.tui", banner_line)
        # Account for top+bottom border rows to avoid clipping text content.
        self.query_one("#header").styles.height = 4
        self.query_one("#footer").styles.height = 5
        self.query_one("#command-center", CommandCenterWidget).update_completions("")
        self.query_one("#command-input", Input).focus()
        self.set_unread_count(self._pending_unread)
        self.set_footer_contributions(self._pending_footer_contributions)
        self.set_interval(1.0, self._check_master_session)
        self._check_master_session()
        self.set_footer_icons(self._pending_footer_icons)
        self.set_footer_runtime_center(self._pending_footer_runtime_center)
        if self.startup_message:
            self.query_one("#footer", FooterWidget).set_message(self.startup_message)
        self._sync_workspace_modal_chrome()
        if self.session_listener is not None:
            self.call_after_refresh(self._attach_session_listener)

    def _attach_session_listener(self) -> None:
        """Restore or create the active session, then reload the sessions sidebar."""
        if self.session_listener is None:
            return
        self.session_listener.attach(self)
        self._session_sidebar.refresh_sessions()

    def on_unmount(self) -> None:
        if self.session_listener is not None:
            self.session_listener.autosave()

    def snapshot_bottom_panel(self) -> list[dict[str, object]]:
        return self._workspace_widget_ref.snapshot_bottom_panel()

    def load_bottom_panel(self, blocks: list[dict[str, object]]) -> None:
        self._workspace_widget_ref.load_bottom_panel(blocks)

    def notify(self, message: str, **_kwargs: object) -> None:
        self.set_footer_message(message)

    def show_timed_toast(self, message: str, severity: str, timeout: float) -> None:
        """Show a Textual toast that closes after ``timeout`` seconds."""
        App.notify(self, message, severity=severity, timeout=timeout)  # type: ignore[arg-type]

    def get_system_commands(self, screen: Screen) -> Iterable[SystemCommand]:
        yield from super().get_system_commands(screen)
        yield SystemCommand("Help", "Show basic commands and help", partial(self.execute_command, "/help"))
        yield SystemCommand(
            "Extensions",
            "Open the extensions list",
            partial(self.execute_command, "/extensions:list"),
        )
        yield SystemCommand(
            "Notifications",
            "Open notifications",
            partial(self.execute_command, "/notifications"),
        )
        yield SystemCommand("Logs", "Open runtime logs", partial(self.execute_command, "/logs"))

    def _apply_region_manifest_v3(self) -> None:
        region_map = {
            "header.main": "#header",
            "footer.main": "#footer",
            "workspace.main": "#workspace",
        }
        for region_key, selector in region_map.items():
            spec = RegionManifestService.spec(region_key)
            if spec is None:
                continue
            widget = self.query_one(selector)
            styles = widget.styles
            if spec.sizing == "fill_slot":
                # The workspace shares its row with the sessions sidebar, so it fills the rest.
                styles.width = "1fr" if selector == "#workspace" else "100%"
                if selector == "#workspace":
                    styles.height = "1fr"
            if spec.overflow == "scroll_both":
                styles.overflow_x = "auto"
                styles.overflow_y = "auto"

    def push_screen(self, *args: Any, **kwargs: Any) -> Any:
        result = super().push_screen(*args, **kwargs)
        self.call_after_refresh(self._sync_workspace_modal_chrome)
        return result

    def pop_screen(self) -> Any:
        result = super().pop_screen()
        self.call_after_refresh(self._sync_workspace_modal_chrome)
        return result

    def on_screen_suspend(self, _event: ScreenSuspend) -> None:
        self._sync_workspace_modal_chrome()

    def on_screen_resume(self, _event: ScreenResume) -> None:
        self._sync_workspace_modal_chrome()

    def on_key(self, event: Key) -> None:
        if self._handle_editable_clipboard_shortcuts(event):
            return

        focused = self.focused
        if (
            self._session_sidebar.display
            and isinstance(focused, Input)
            and focused.id == "command-input"
            and event.key in SIDEBAR_GLOBAL_KEYS
            and self._session_sidebar.run_shortcut(event.key)
        ):
            event.prevent_default()
            event.stop()
            return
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

        try:
            action()
        except SkipAction:
            # Empty selection: let Textual bindings copy the screen selection.
            return False
        event.prevent_default()
        event.stop()
        return True

    def on_header_widget_unread_clicked(self, _event: HeaderWidget.UnreadClicked) -> None:
        if self._live_terminal_active():
            return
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

    def on_extension_settings_screen_back_requested(
        self,
        event: ExtensionSettingsScreen.BackRequested,
    ) -> None:
        self.execute_command("/extension:list", clear_after=False)

    def on_extension_settings_screen_session_closed(
        self,
        event: ExtensionSettingsScreen.SessionClosed,
    ) -> None:
        if not event.dirty:
            return
        runtime = getattr(self, "runtime", None)
        block_reason = getattr(runtime, "edit_block_message", None)
        reason = block_reason() if callable(block_reason) else None
        if isinstance(reason, str) and reason.strip():
            self.set_footer_message(reason)
            return
        finalize = getattr(runtime, "finalize_settings_changes", None)
        if not callable(finalize):
            return
        message = finalize()
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)

    def on_login_screen_submitted(self, event: object) -> None:
        runtime = getattr(self, "runtime", None)
        unlock = getattr(runtime, "unlock_master_key", None)
        if not callable(unlock):
            self.set_footer_message(required_screen_text("workspace-secrets-service-unavailable"))
            return
        master_key = getattr(event, "master_key", "")
        confirmation = getattr(event, "confirmation", None)
        message = unlock(master_key, confirmation)
        if isinstance(message, str) and message.strip():
            self.set_footer_message(message)
        screen = getattr(event, "screen", None)
        if screen is not None and hasattr(screen, "apply_result"):
            screen.apply_result(unlocked=not self.locked_mode, message=message)

    def _check_master_session(self) -> None:
        runtime = getattr(self, "runtime", None)
        check = getattr(runtime, "check_master_session_state", None)
        if callable(check):
            check()

    def on_notifications_page_screen_read_toggled(
        self,
        event: NotificationsPageScreen.ReadToggled,
    ) -> None:
        callback = self._notification_toggle_read
        if not callable(callback):
            return
        changed = bool(callback(event.notification_id, event.read))
        if changed:
            state = (
                required_screen_text("workspace-state-read")
                if event.read
                else required_screen_text("workspace-state-unread")
            )
            self.set_footer_message(
                required_screen_format("workspace-notification-marked-state", state=state)
            )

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
        """Set the master-key lock. Workflow locks use set_workflow_locked."""
        self._master_locked = bool(locked_mode)
        self._apply_lock()

    def set_workflow_locked(self, locked: bool) -> None:
        self._workflow_locked = bool(locked)
        self._apply_lock()

    def _apply_lock(self) -> None:
        self.locked_mode = self._master_locked or self._workflow_locked
        command_center = self.query_one("#command-center", CommandCenterWidget)
        command_center.set_locked_mode(self.locked_mode)

    def workflow_started(self, workflow_id: str, workflow_type: str) -> None:
        self.set_workflow_locked(True)
        if self.session_listener is not None:
            self.session_listener.workflow_started(workflow_id, workflow_type)

    def workflow_step(self, step_id: str) -> None:
        if self.session_listener is not None:
            self.session_listener.workflow_step(step_id)

    def workflow_cancel_requested(self) -> bool:
        if self.session_listener is None:
            return False
        return self.session_listener.workflow_cancel_requested()

    def workflow_finished(self) -> None:
        if self.session_listener is not None:
            self.session_listener.workflow_finished()
        else:
            self.set_workflow_locked(False)

    def restore_screen(self, name: str | None) -> None:
        """Open the named activity page, or close the open one when name is None."""
        workspace = self.query_one("#workspace", WorkspaceWidget)
        if name is None:
            if workspace.activity_open:
                self.close_workspace_activity()
            return
        opener = getattr(getattr(self, "runtime", None), "open_screen", None)
        if callable(opener):
            opener(self, name)

    def _note_screen(self, name: str | None) -> None:
        if self.session_listener is not None:
            self.session_listener.screen_changed(name)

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
        self._sync_workspace_modal_chrome()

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
        self._sync_workspace_modal_chrome()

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
        self._sync_workspace_modal_chrome()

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
        if center.is_read_only:
            return

        self.execute_command(event.value, clear_after=True)

    def reload_pending(self) -> bool:
        """Return True while a queued reload waits for active work to finish."""
        runtime = getattr(self, "runtime", None)
        return bool(getattr(runtime, "reload_pending", False))

    def execute_command(self, raw: str, clear_after: bool = True) -> str | None:
        """Run one command line and return the registered command's message, if any."""
        raw = raw.strip()
        if not raw:
            return None
        if self.session_listener is not None:
            self.session_listener.command_submitted(raw)

        if self._dispatch_input_prefix(raw):
            return None
        if self._dispatch_inline_prefix(raw):
            return None

        try:
            if raw == "?":
                self._open_general_help()
                self.set_footer_message(required_screen_text("workspace-help-opened"))
                return None
            if raw.endswith(":?"):
                self._open_command_help(raw[:-2])
                return None

            chunks = raw.split()
            return self._run_registered_command(chunks[0], chunks[1:], raw)
        finally:
            if clear_after:
                center = self.query_one("#command-center", CommandCenterWidget)
                center.clear_command()
                if self._command_center_prefix:
                    center.set_command(self._command_center_prefix)
                self.set_footer_key_hints(_DEFAULT_KEY_HINTS)
            # Any command can switch, rename, create, or delete sessions.
            self._session_sidebar.refresh_if_shown()

    def run_command_with_args(self, command: str, args: list[str]) -> None:
        """Run a registered command with exact argument values, as a markdown action does."""
        raw = " ".join([command, *args])
        if self.session_listener is not None:
            self.session_listener.command_submitted(raw)
        try:
            self._run_registered_command(command, args, raw)
        finally:
            self._session_sidebar.refresh_if_shown()

    def _run_registered_command(self, command: str, args: list[str], raw: str) -> str | None:
        if not command.startswith("/"):
            command = f"/{command}"
        try:
            message = self.command_registry.execute(
                command=command,
                app=self,
                args=args,
                locked_mode=self.locked_mode,
            )
            if isinstance(message, str) and message.strip():
                self.set_footer_message(message)
                return message
        except KeyError:
            self.set_footer_message(required_screen_format("workspace-command-unknown", command=raw))
        except PermissionError:
            self.set_footer_message(required_screen_format("workspace-command-blocked-locked", command=raw))
        return None

    def refresh_session_sidebar(self) -> None:
        """Reload the sessions sidebar after a session changes outside a slash command."""
        self._session_sidebar.refresh_if_shown()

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
        self._open_workspace_activity(CommandHelpScreen(title, markdown, base_dir=base_dir))

    def open_extensions_page(
        self,
        entries: list[dict[str, str]],
        sources: list[str],
    ) -> None:
        self._open_workspace_activity(ExtensionsPageScreen(entries, sources))
        self._note_screen("extensions")

    def open_extension_settings_page(
        self,
        extension_name: str,
        version: str,
        entry_point: str,
        defaults: dict[str, object],
        overrides: dict[str, object],
        descriptions: dict[str, str],
    ) -> None:
        self._open_workspace_activity(
            ExtensionSettingsScreen(
                extension_name=extension_name,
                version=version,
                entry_point=entry_point,
                defaults=defaults,
                overrides=overrides,
                descriptions=descriptions,
            )
        )

    def open_login_page(self, requires_confirmation: bool, *, locked: bool = False) -> None:
        from brave_tui.tui_dashboard.workspace.components.login.brave_tui_login_screen import LoginScreen

        if self.has_screen("login-page"):
            return
        self._push_workspace_modal(LoginScreen(requires_confirmation=requires_confirmation, locked=locked))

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
        self._open_workspace_activity(NotificationsPageScreen(entries))
        self._note_screen("notifications")

    def open_logs_page(self, entries: list[dict[str, str]], detail_loader=None) -> None:
        self._open_workspace_activity(LogsPageScreen(entries, detail_loader=detail_loader))
        self._note_screen("logs")

    def close_workspace_activity(self, result: object = None) -> None:
        """Hide the workspace activity panel and pass ``result`` to its callback."""
        callback = self._pop_activity_callback()
        self.query_one("#workspace", WorkspaceWidget).hide_activity()
        self._sync_workspace_modal_chrome()
        self.query_one("#command-input", Input).focus()
        self._note_screen(None)
        if callable(callback):
            callback(result)

    def dismiss_workspace_activity(self, panel: Widget, result: object = None) -> None:
        """Close ``panel`` only when it is the active workspace activity."""
        if panel is not self._activity_panel:
            return
        self.close_workspace_activity(result)

    def _pop_activity_callback(self) -> Callable[[object], None] | None:
        callback = self._activity_callback
        self._activity_panel = None
        self._activity_callback = None
        return callback

    def _close_activity_ids(self, panel_ids: set[str]) -> None:
        panel = self._activity_panel
        if panel is None or getattr(panel, "id", "") not in panel_ids:
            return
        self.close_workspace_activity(None)

    def clear_workspace(self) -> None:
        self.close_input_form_popup()
        if isinstance(self._activity_panel, BraveTuiWorkspaceBsmlScreen):
            self.close_workspace_screen(self._activity_panel.id)
        self.query_one("#workspace", WorkspaceWidget).reset_view()
        self._sync_workspace_modal_chrome()
        self._note_screen(None)

    def _dismiss_workspace_modals(self) -> None:
        for screen in reversed(list(self._screen_stack)):
            if not isinstance(screen, ModalScreen):
                continue
            try:
                screen.dismiss(None)
            except ScreenStackError:
                continue

    def _open_workspace_activity(
        self,
        panel: Widget,
        callback: Callable[[object], None] | None = None,
        title: str | None = None,
    ) -> None:
        # A live session owns the keys, so Escape must reach the program, not a panel.
        if self._live_terminal_active():
            return
        self._dismiss_workspace_modals()
        previous = self._pop_activity_callback()
        if callable(previous):
            previous(None)
        self._activity_panel = panel
        self._activity_callback = callback
        self.query_one("#workspace", WorkspaceWidget).show_activity(panel, title=title)
        self._sync_workspace_modal_chrome()

    def open_workspace_screen(
        self,
        screen_id: str,
        bsml_path: str,
        model: dict[str, object],
        on_event,
        key_bindings: dict[str, str],
    ) -> None:
        """Show the BSML screen ``bsml_path`` in the workspace activity area."""
        template = Path(bsml_path).read_text(encoding="utf-8")
        self._open_workspace_activity(
            BraveTuiWorkspaceBsmlScreen(
                screen_id=screen_id,
                template=template,
                model=model,
                on_event=on_event,
                key_bindings=key_bindings,
            )
        )

    def update_workspace_screen(self, screen_id: str, model: dict[str, object]) -> None:
        """Re-render the open workspace screen ``screen_id`` with ``model``.

        Raises:
            ValueError: If ``screen_id`` is not the open workspace screen.
        """
        panel = self._require_workspace_screen(screen_id)
        panel.update_model(model)

    def bind_workspace_widget(
        self,
        screen_id: str,
        element_id: str,
        bind: Callable[[Widget], None],
    ) -> None:
        """Run ``bind`` with the widget ``element_id`` of the open workspace screen ``screen_id``.

        Raises:
            ValueError: If the screen is not open, or the element is not on it yet.
        """
        body = self._require_workspace_screen(screen_id).query_one(BsmlWidget)
        widget = body.widget_by_id.get(element_id)
        if widget is None:
            raise ValueError(
                f"element '{element_id}' is not on workspace screen '{screen_id}'. "
                "fix: check the element id in the BSML, and wait until the screen is drawn."
            )
        bind(widget)

    def close_workspace_screen(self, screen_id: str) -> None:
        """Close the workspace screen ``screen_id`` when it is open."""
        panel = self._activity_panel
        if panel is None or getattr(panel, "id", "") != screen_id:
            return
        self.close_workspace_activity(None)

    def _require_workspace_screen(self, screen_id: str) -> BraveTuiWorkspaceBsmlScreen:
        panel = self._activity_panel
        if not isinstance(panel, BraveTuiWorkspaceBsmlScreen) or getattr(panel, "id", "") != screen_id:
            raise ValueError(
                f"workspace screen '{screen_id}' is not open. fix: open the screen before you update it."
            )
        return panel

    def open_input_form_popup(
        self,
        schema: dict[str, object],
        on_done,
        validator=None,
        owner: str | None = None,
    ) -> None:
        self._open_workspace_activity(
            InputFormPopupScreen(
                schema=schema,
                validator=validator,
            ),
            callback=on_done,
            title=owner,
        )

    def close_input_form_popup(self) -> None:
        self._close_activity_ids({"input-form-popup"})

    def _push_workspace_modal(
        self,
        screen: ModalScreen[object],
        callback: Callable[[object], None] | None = None,
    ) -> None:
        self._set_command_center_visible(False)

        def _on_dismiss(result: object) -> None:
            self._sync_workspace_modal_chrome()
            if callable(callback):
                callback(result)

        self.push_screen(screen, callback=_on_dismiss)
        self._sync_workspace_modal_chrome()

    def _workspace_modal_open(self) -> bool:
        return self._top_workspace_modal() is not None

    def _command_center_popup_open(self) -> bool:
        if isinstance(self._activity_panel, BraveTuiWorkspaceBsmlScreen):
            return True
        panel_id = getattr(self._activity_panel, "id", None) or ""
        return panel_id in _COMMAND_CENTER_HIDING_PANEL_IDS

    def _top_workspace_modal(self):
        for screen in reversed(list(self._screen_stack)):
            if isinstance(screen, ModalScreen):
                return screen
        return None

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

    def register_input_prefix(self, prefix: str, handler: Callable[[object, str], None]) -> None:
        """Route command-center input starting with ``prefix`` to ``handler``."""
        if not prefix or prefix.startswith("/"):
            raise ValueError("Input prefix must be non-empty and must not start with '/'.")
        self._input_prefix_handlers[prefix] = handler

    def register_inline_prefix(self, prefix: str, handler: Callable[[object, str, int], None]) -> None:
        """Route command-center input containing ``prefix`` after whitespace to ``handler``."""
        if not prefix or prefix.startswith("/"):
            raise ValueError("Inline prefix must be non-empty and must not start with '/'.")
        self._inline_prefix_handlers[prefix] = handler

    def _reject_while_locked(self, raw: str) -> bool:
        if not self.locked_mode:
            return False
        self.set_footer_message(required_screen_format("workspace-command-blocked-locked", command=raw))
        return True

    def _dispatch_input_prefix(self, raw: str) -> bool:
        for prefix in sorted(self._input_prefix_handlers, key=len, reverse=True):
            if raw.startswith(prefix):
                if self._reject_while_locked(raw):
                    return True
                self._input_prefix_handlers[prefix](self, raw)
                return True
        return False

    def _dispatch_inline_prefix(self, raw: str) -> bool:
        for prefix in sorted(self._inline_prefix_handlers, key=len, reverse=True):
            index = _find_inline_prefix(raw, prefix)
            if index is not None:
                if self._reject_while_locked(raw):
                    return True
                self._inline_prefix_handlers[prefix](self, raw, index)
                return True
        return False

    def set_command_center_text(self, text: str) -> None:
        self.query_one("#command-center", CommandCenterWidget).set_command(text)

    def set_command_center_prefix(self, prefix: str | None) -> None:
        """Keep ``prefix`` in the command center after each run. ``None`` turns it off.

        The prefix is put in the input now and again after each submitted command.
        The user can delete it to run another command.
        """
        self._command_center_prefix = prefix or None
        self.set_command_center_text(self._command_center_prefix or "")

    def set_command_center_read_only(self, read_only: bool) -> None:
        self.query_one("#command-center", CommandCenterWidget).set_read_only(read_only)

    def command_running(self) -> bool:
        return self.query_one("#command-center", CommandCenterWidget).is_read_only

    def show_bottom_panel(self, title: str, text: str) -> None:
        self.query_one("#workspace", WorkspaceWidget).show_bottom_panel(title, text)
        self._session_output_changed()

    def append_bottom_panel(self, block: BottomPanelBlock) -> None:
        self.query_one("#workspace", WorkspaceWidget).append_bottom_panel(block)
        self._session_output_changed()

    def replace_last_bottom_panel(self, block: BottomPanelBlock) -> None:
        self.query_one("#workspace", WorkspaceWidget).replace_last_bottom_panel(block)
        self._session_output_changed()

    def _session_output_changed(self) -> None:
        if self.session_listener is not None:
            self.session_listener.output_changed()

    def start_live_terminal(self, session: LiveTerminalSession, on_exit: Callable[[], None]) -> None:
        self.query_one("#workspace", WorkspaceWidget).start_live_terminal(
            session, lambda: (self._focus_command_input(), on_exit())
        )

    def _focus_command_input(self) -> None:
        self.query_one("#command-input", Input).focus()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        # While a live terminal owns the keys, app shortcuts (including ctrl+q quit) are off.
        if self._live_terminal_active():
            return False
        return super().check_action(action, parameters)

    def _live_terminal_active(self) -> bool:
        try:
            return self.query_one("#workspace", WorkspaceWidget).live_terminal_active()
        except NoMatches:
            return False

    def action_toggle_bottom_panel(self) -> None:
        self.query_one("#workspace", WorkspaceWidget).toggle_bottom_panel_expanded()

    def action_command_palette(self) -> None:
        # The palette runs commands around the master-key lock, so it stays shut while locked.
        if self.locked_mode:
            self.set_footer_message(COMMAND_PALETTE_LOCKED_MESSAGE)
            return
        super().action_command_palette()

    def action_copy_bottom_panel(self) -> None:
        text = self.query_one("#workspace", WorkspaceWidget).newest_bottom_panel_text()
        if text is None:
            self.notify(NO_OUTPUT_TO_COPY_MESSAGE, severity="warning", timeout=2)
            return
        if write_system_clipboard(text):
            self.notify(COPIED_MESSAGE, timeout=2)
            return
        self.copy_to_clipboard(text)
        self.notify(FALLBACK_MESSAGE, severity="warning", timeout=6)

    def action_toggle_session_sidebar(self) -> None:
        if self._session_sidebar_suppressed:
            self._session_sidebar_restore = not self._session_sidebar_restore
            return
        self._session_sidebar.toggle()

    def bind_session_sidebar(self, source: SessionSidebarSource) -> None:
        self._session_sidebar.bind(source)

    def show_session_sidebar(self) -> None:
        if self._session_sidebar_suppressed:
            self._session_sidebar_restore = True
            return
        self._session_sidebar.show()

    def _sync_session_sidebar_suppression(self, suppressed: bool) -> None:
        """Hide the sidebar while a command popup is open and restore its prior state after."""
        if suppressed == self._session_sidebar_suppressed:
            return
        self._session_sidebar_suppressed = suppressed
        if suppressed:
            self._session_sidebar_restore = self._session_sidebar.display
            if self._session_sidebar.display:
                self._session_sidebar.hide()
        elif self._session_sidebar_restore:
            self._session_sidebar.show()

    def action_prompt_editor(self) -> None:
        command_center = self.query_one("#command-center", CommandCenterWidget)

        def _apply(text: str | None) -> None:
            if text is not None:
                command_center.set_command(text)

        self._open_workspace_activity(
            MarkdownEditorScreen(command_center.command_value),
            callback=_apply,
        )

    def hide_bottom_panel(self) -> None:
        self.query_one("#workspace", WorkspaceWidget).hide_bottom_panel()

    def _sync_workspace_modal_chrome(self) -> None:
        """Single entry point that hides or shows chrome for every screen kind.

        Modal screens and workspace pages (markdown, layout, JSON) both suspend
        the bottom panel. Modals and command-center popups hide the command center.
        """
        modal_open = self._workspace_modal_open()
        popup_open = self._command_center_popup_open()
        self._sync_session_sidebar_suppression(modal_open or popup_open)
        self._set_command_center_visible(
            self._workspace_command_center_requested_visible and not modal_open and not popup_open
        )
        for workspace in self.query(WorkspaceWidget):
            workspace.set_bottom_panel_suspended(_MODAL_SUSPEND_REASON, modal_open)
            workspace.set_bottom_panel_suspended(_PAGE_SUSPEND_REASON, workspace.page_loaded)
            workspace.set_bottom_panel_suspended(_ACTIVITY_SUSPEND_REASON, workspace.activity_open)

    def _open_general_help(self) -> None:
        if self.help_markdown:
            self.show_markdown_popup(
                required_screen_text("workspace-help-title"),
                self.help_markdown,
                base_dir=self.help_base_dir,
            )
            return

        commands = self.command_registry.all(locked_mode=self.locked_mode)
        sections = [
            f"# {required_screen_text('workspace-help-title')}",
            "",
            required_screen_text("workspace-help-heading-commands"),
        ]
        for name in commands:
            description = self.command_registry.describe(name) or required_screen_text(
                "workspace-command-no-description"
            )
            sections.append(f"- `{name}`: {description}")
        self.show_markdown_popup(
            required_screen_text("workspace-help-title"),
            "\n".join(sections),
            base_dir=self.help_base_dir,
        )

    def _open_command_help(self, command: str) -> None:
        normalized = command.strip()
        if not normalized.startswith("/"):
            normalized = f"/{normalized}"
        footer = self.query_one("#footer", FooterWidget)

        if not self.command_registry.exists(normalized):
            footer.set_message(required_screen_format("workspace-command-unknown", command=normalized))
            return

        man_page = self.command_registry.man_page(normalized)
        if not man_page:
            footer.set_message(required_screen_format("workspace-manual-missing", command=normalized))
            return

        title = required_screen_format("workspace-command-manual-title", command=normalized)
        self.show_markdown_popup(title, man_page, base_dir=self.help_base_dir)
        footer.set_message(required_screen_format("workspace-manual-opened", command=normalized))
