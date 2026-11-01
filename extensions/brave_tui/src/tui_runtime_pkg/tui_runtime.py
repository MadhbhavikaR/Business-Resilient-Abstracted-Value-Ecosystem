"""Runtime kernel services for the Story 010 TUI shell."""

from __future__ import annotations

import asyncio
from collections import deque
import logging
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
import importlib.metadata
import shutil
import subprocess
from types import SimpleNamespace
from typing import Any, cast

from textual.css.query import NoMatches
import yaml

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.config.models import Config
from brave.core.extensions.loader import load_extension
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.extensions import discover_extensions
from brave.engine.context import EngineContext
from brave.engine.services import ServiceRegistry

from tui_state.artifacts import ArtifactStore
from tui_shell.commands import CommandRegistry
from tui_events.event_bus import EventBus
from tui_shell.footer_status_layout import FooterStatusLayout
from tui_notifications.notification_center import NotificationCenterModel
from tui_notifications.notifications import NotificationStore
from tui_state.persistence import WorkflowPersistenceRepository
from tui_runtime_pkg.reminders import ReminderScheduler
from tui_runtime_pkg.tui_builtin_command_registrar import TuiBuiltinCommandRegistrar
from tui_runtime_pkg.resume_screen import ResumeScreen
from tui_runtime_pkg.runtime_workers import RuntimeWorkerManager
from tui_runtime_pkg.extension_source_installer import ExtensionSourceInstaller
from tui_runtime_pkg.core_bridge import RuntimeCoreBridge
from tui_runtime_pkg.update_notifier import ReleaseUpdateNotifier
from tui_runtime_pkg.runtime_log_store import RuntimeLogStore
from brave_tui_sdk.extension_sdk import TuiExtensionSdk
from tui_models.footer_icon_contribution import FooterIconContribution
from tui_models.status_contribution import StatusContribution
from tui_surfaces.surfaces import SurfaceManager
from tui_shell.tui_app import TuiApp
from tui_workflows.runtime import WorkflowRuntime

_log = logging.getLogger(__name__)
_BRAVE_STREAM_HANDLER_MARKER = "_brave_logging"


class TuiRuntime:
    """Owns shell services and wires built-in slash commands."""

    _GENERAL_FILE_LOG_DEFAULT = "~/.brave/logs/brave.log"
    _GENERAL_EXTENSION_NAME = "general"
    _GENERAL_EXTENSION_VERSION = "framework"
    _GENERAL_EXTENSION_ENTRY_POINT = "brave.core:general"
    _GENERAL_EXTENSION_DESCRIPTION = (
        "Framework-wide settings (logging and shared runtime controls)."
    )
    _GENERAL_SETTING_DEFAULTS: dict[str, object] = {
        "log.level": "info",
        "general.log.file.enabled": False,
        "general.log.file.path": _GENERAL_FILE_LOG_DEFAULT,
        "general.log.file.level": "info",
        "general.log.file.max_mb": 50,
        "general.master_login.timeout_minutes": 15,
        "general.master_login.warn_before_minutes": 2,
        "general.update.repository": (
            "lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem"
        ),
        "general.update.check.enabled": True,
        "general.update.check.interval_hours": 24,
        "security.master_key.mode": "auto",
    }
    _GENERAL_SETTING_DESCRIPTIONS: dict[str, str] = {
        "log.level": "Console log verbosity for the framework runtime.",
        "general.log.file.enabled": "Enable framework-wide rotating file logging.",
        "general.log.file.path": "Path to the framework log file.",
        "general.log.file.level": "Log level used for file logging output.",
        "general.log.file.max_mb": "Maximum log file size (MB) before rotation.",
        "general.master_login.timeout_minutes": (
            "Master-key session timeout in minutes before the TUI re-locks."
        ),
        "general.master_login.warn_before_minutes": (
            "Warning lead time in minutes before master-key session timeout."
        ),
        "general.update.repository": "GitHub repository used for update checks.",
        "general.update.check.enabled": "Enable or disable startup update checks.",
        "general.update.check.interval_hours": "Minimum hours between update checks.",
        "security.master_key.mode": "Secrets master-key mode: auto, prompt, env, managed.",
    }
    _FILE_LOG_LINE_RE = re.compile(
        r"^(?P<timestamp>\S+\s+\S+)\s+(?P<level>[A-Z]+)\s+(?P<logger>[^:]+):\s(?P<message>.*)$"
    )
    _EXTENSION_STYLE_SCOPE = "#workspace"
    _EXTENSION_STYLE_MAX_ANCESTOR_DEPTH = 4
    _SHELL_OWNED_STYLE_EXTENSIONS = {"brave_tui"}
    _RESTRICTED_STYLE_TOKENS = {
        "header",
        "footer",
        "command-center",
        "command-input",
        "command-suggestions",
        "workspace",
    }
    _STYLE_RULE_SELECTOR_RE = re.compile(r"(?m)^\s*([^{@][^{]*)\{")
    _STYLE_TOKEN_RE = re.compile(r"[#.](?P<token>[a-zA-Z_][a-zA-Z0-9_-]*)")

    def __init__(self, config: dict[str, object] | None = None) -> None:
        self._config = dict(config or {})
        self._general_config: dict[str, object] = {}
        self.event_bus = EventBus()
        self.commands = CommandRegistry()
        self.surfaces = SurfaceManager()
        self.workflows = WorkflowRuntime(self.event_bus)
        self.persistence = WorkflowPersistenceRepository(self.home_root)
        self.artifacts = ArtifactStore(self.home_root)
        self.reminders = ReminderScheduler()
        self.notifications = NotificationStore()
        self.notification_center = NotificationCenterModel(self.notifications)
        self.logs = RuntimeLogStore()
        self.runtime_workers = RuntimeWorkerManager(self.event_bus)
        self._core_bridge = RuntimeCoreBridge()

        self._status_layout = FooterStatusLayout()
        self._status_contributions: dict[tuple[str, str], StatusContribution] = {}
        self._status_icons: dict[tuple[str, str], FooterIconContribution] = {}
        self._extension_state: dict[str, dict[str, object]] = {}
        self._capability_handlers: dict[str, tuple[str, object]] = {}
        self._extension_commands: dict[str, set[str]] = {}

        self._resume_screen: ResumeScreen | None = None
        self._pending_discard_id: str | None = None
        self._sdk = TuiExtensionSdk(self)
        self._active_app: TuiApp | None = None
        self._services: ServiceRegistry | None = None
        self._hot_loaded_extensions: dict[str, object] = {}
        self._reload_pending = False
        self._startup_sources_loaded = False
        self._startup_reload_notice = ""
        self._restart_requested = False
        self._session_monitor_task: asyncio.Task[None] | None = None
        self._session_warning_open = False
        self._settings_reload_notification_pending = False
        self._settings_reload_staged = False
        self._master_login_timeout_seconds = 15.0 * 60.0
        self._master_login_warn_before_seconds = 2.0 * 60.0
        self._refresh_master_login_timeout_settings()
        self._update_notifier = ReleaseUpdateNotifier()
        self._update_notifications_published = False
        self._last_update_check_at: datetime | None = None
        self._register_builtin_commands()

    @property
    def home_root(self) -> Path:
        """Configured runtime root for persistence/runtime/cache assets."""
        configured = str(self._config.get("home_root") or "~/.brave/tui")
        return Path(configured).expanduser()

    def command_sdk(self) -> Any:
        """Return the command namespace of the TUI SDK."""
        return cast(Any, self._sdk).commands

    def set_general_config(self, config: dict[str, object] | None) -> None:
        """Update global runtime settings sourced from core ``general.*`` keys."""
        self._general_config = dict(config or {})
        self._refresh_master_login_timeout_settings()

    def _refresh_master_login_timeout_settings(self) -> None:
        timeout_minutes = self._parse_float(
            self._effective_master_login_setting(
                config_key="master_login.timeout_minutes",
                override_key="general.master_login.timeout_minutes",
                default=15.0,
            ),
            15.0,
        )
        warn_minutes = self._parse_float(
            self._effective_master_login_setting(
                config_key="master_login.warn_before_minutes",
                override_key="general.master_login.warn_before_minutes",
                default=2.0,
            ),
            2.0,
        )
        self._master_login_timeout_seconds = max(60.0, timeout_minutes * 60.0)
        self._master_login_warn_before_seconds = max(30.0, warn_minutes * 60.0)
        if self._master_login_warn_before_seconds >= self._master_login_timeout_seconds:
            self._master_login_warn_before_seconds = max(
                30.0,
                self._master_login_timeout_seconds - 30.0,
            )

    def _effective_master_login_setting(
        self,
        *,
        config_key: str,
        override_key: str,
        default: float,
    ) -> object:
        if config_key in self._general_config:
            return self._general_config[config_key]
        runtime_overrides = self._read_general_overrides()
        if override_key in runtime_overrides:
            return runtime_overrides[override_key]
        return default

    def _parse_float(self, value: object, fallback: float) -> float:
        try:
            if isinstance(value, bool):
                return fallback
            if isinstance(value, (int, float, str)):
                return float(value)
            return fallback
        except (TypeError, ValueError):
            return fallback

    def _parse_int(self, value: object, fallback: int) -> int:
        try:
            if isinstance(value, bool):
                return fallback
            if isinstance(value, int):
                return value
            if isinstance(value, float):
                return int(value)
            if isinstance(value, str):
                return int(value)
            return fallback
        except (TypeError, ValueError):
            return fallback

    def _log_exception(self, logger_name: str, message: str, exc: Exception) -> None:
        logging.getLogger(logger_name).exception("%s: %s", message, exc)
        self.logs.append_runtime_entry(
            logger=logger_name,
            level="ERROR",
            message=f"{message}: {exc}",
        )

    def extension_sdk(self) -> TuiExtensionSdk:
        """Preferred Story 040 SDK facade exposed to extensions."""
        return self._sdk

    def bind_services(self, services: ServiceRegistry) -> None:
        """Attach engine service registry for runtime command integrations."""
        self._services = services
        self._configure_master_session_timeout()
        self._maybe_load_recorded_sources_on_startup()
        self._publish_update_notifications_once()

    def _configure_master_session_timeout(self) -> None:
        if self._services is None or "secrets.store" not in self._services:
            return
        store = self._services.get("secrets.store")
        configure_timeout = getattr(store, "configure_session_timeout", None)
        if callable(configure_timeout):
            configure_timeout(self._master_login_timeout_seconds)

    def _maybe_load_recorded_sources_on_startup(self) -> None:
        if self._startup_sources_loaded:
            return
        if self._services is None:
            return
        if "engine.registry" not in self._services:
            return

        summary = self._reload_extensions_now()
        if "failed" in summary:
            self._startup_reload_notice = summary
        self._startup_sources_loaded = True

    def _publish_update_notifications_once(self) -> None:
        if self._update_notifications_published:
            return
        if not self._general_bool_setting("general.update.check.enabled"):
            self._update_notifications_published = True
            return
        interval_hours = self._general_interval_hours_setting()
        now = self._now()
        if (
            self._last_update_check_at is not None
            and (now - self._last_update_check_at).total_seconds() < interval_hours * 3600.0
        ):
            return
        self._update_notifications_published = True
        self._last_update_check_at = now

        http_client = None
        if self._services is not None and "http.client" in self._services:
            http_client = self._services.get("http.client")
        repository = self._general_repository_setting()
        set_repository = getattr(self._update_notifier, "set_repository", None)
        if callable(set_repository):
            set_repository(repository)

        try:
            try:
                actions = self._update_notifier.check(
                    current_cli_version=self._current_cli_version(),
                    extension_versions=self._installed_extension_versions(),
                    http_client=http_client,
                )
            except TypeError as exc:
                if "http_client" not in str(exc):
                    raise
                actions = self._update_notifier.check(
                    current_cli_version=self._current_cli_version(),
                    extension_versions=self._installed_extension_versions(),
                )
        except (OSError, RuntimeError, ValueError) as exc:
            self._log_exception(
                logger_name="brave.tui.updates",
                message="update check skipped",
                exc=exc,
            )
            return

        for action in actions:
            self.push_notification(
                severity="info",
                source="updates",
                text=action.text,
                action_command=action.action_command,
            )

    def _current_cli_version(self) -> str | None:
        try:
            return importlib.metadata.version("brave-core")
        except importlib.metadata.PackageNotFoundError:
            return None

    def _installed_extension_versions(self) -> dict[str, str]:
        if self._services is None or "engine.registry" not in self._services:
            return {}

        registry = self._services.get("engine.registry")
        if registry is None:
            return {}
        if hasattr(registry, "list_manifests"):
            manifests = registry.list_manifests()
        elif hasattr(registry, "names") and hasattr(registry, "get"):
            manifests = [registry.get(name) for name in registry.names]
        else:
            return {}

        versions: dict[str, str] = {}
        for manifest in manifests:
            name = str(getattr(manifest, "name", "")).strip()
            version = str(getattr(manifest, "version", "")).strip()
            if name and version:
                versions[name] = version
        return versions

    def create_app(self) -> TuiApp:
        """Build a fresh app instance with fixed shell geometry."""
        command_suggestion_rows = self._parse_int(
            self._config.get("command_suggestion_rows", 5),
            5,
        )
        startup_message = self._startup_message()
        app = TuiApp(
            command_registry=self.commands,
            event_bus=self.event_bus,
            startup_message=startup_message,
            command_suggestion_rows=command_suggestion_rows,
            help_markdown=self._load_help_markdown("README.md"),
            help_base_dir=self._help_dir(),
        )
        cast(Any, app).resume_screen = self._resume_screen
        app.prime_chrome(
            unread=self.notifications.unread_count(),
            contributions=self.status_contributions(),
            runtime_center=self._runtime_center_text(),
            icons=self.status_icons(),
        )
        app.runtime = self  # type: ignore[attr-defined]
        self._apply_extension_styles(app)
        self._active_app = app
        self._start_session_monitor()
        return app

    def run(self) -> None:
        """Launch the shell application until the user exits."""
        while True:
            self._restart_requested = False
            app = self.create_app()
            detached_handlers = self._detach_console_stream_handlers()
            try:
                app.run()
            finally:
                self._restore_console_stream_handlers(detached_handlers)
                # Avoid stale widget queries after app shutdown.
                self._active_app = None
                self._stop_session_monitor()
            if not self._restart_requested:
                break

    def _detach_console_stream_handlers(self) -> list[logging.Handler]:
        root = logging.getLogger()
        detached: list[logging.Handler] = []
        for handler in list(root.handlers):
            if getattr(handler, _BRAVE_STREAM_HANDLER_MARKER, False):
                root.removeHandler(handler)
                detached.append(handler)
        return detached

    def _restore_console_stream_handlers(self, handlers: list[logging.Handler]) -> None:
        if not handlers:
            return
        root = logging.getLogger()
        for handler in handlers:
            if handler not in root.handlers:
                root.addHandler(handler)

    def _start_session_monitor(self) -> None:
        self._stop_session_monitor()
        self._session_warning_open = False
        task = self._create_background_task(self._session_monitor_loop)
        if task is not None:
            self._session_monitor_task = task

    def _stop_session_monitor(self) -> None:
        if self._session_monitor_task is None:
            return
        self._session_monitor_task.cancel()
        self._session_monitor_task = None

    def _create_background_task(self, coroutine_factory):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return None
        return loop.create_task(coroutine_factory())

    async def _session_monitor_loop(self) -> None:
        try:
            while self._active_app is not None:
                self._check_master_session_state()
                await asyncio.sleep(1.0)
        except asyncio.CancelledError:
            return

    def _check_master_session_state(self) -> None:
        if self._services is None or "secrets.store" not in self._services:
            return
        store = self._services.get("secrets.store")
        app = self._active_app
        if app is None:
            return

        if not bool(getattr(store, "unlocked", False)):
            self._handle_locked_session(app, store)
            return

        self._handle_unlocked_session(store)

    def _handle_locked_session(self, app, store) -> None:
        app.set_locked_mode(True)
        if not app.has_screen("login-page"):
            needs_setup = bool(getattr(store, "needs_master_key_setup", lambda: False)())
            app.open_login_page(needs_setup)
        self._session_warning_open = False

    def _handle_unlocked_session(self, store) -> None:
        if self._active_app is not None:
            self._active_app.set_locked_mode(False)
        seconds_until_lock = getattr(store, "seconds_until_lock", None)
        if not callable(seconds_until_lock):
            self._session_warning_open = False
            return

        remaining = seconds_until_lock()
        if remaining is None:
            self._session_warning_open = False
            return
        if remaining <= 0:
            self._lock_master_session("master-key session expired; login required")
            return
        if remaining > self._master_login_warn_before_seconds:
            self._session_warning_open = False
            return
        if self._session_warning_open:
            return
        self._session_warning_open = True
        self._open_session_extend_prompt(int(remaining))

    def _open_session_extend_prompt(self, remaining_seconds: int) -> None:
        if self._active_app is None:
            return

        def _done(values: dict[str, object] | None) -> None:
            self._session_warning_open = False
            choice = str((values or {}).get("extend") or "").strip().lower()
            if values is None or choice != "yes":
                self._lock_master_session("master-key session locked")
                return
            store = self._services.get("secrets.store") if self._services is not None else None
            extend = getattr(store, "extend_session", None)
            if callable(extend):
                extend()
            if self._active_app is not None:
                self._active_app.set_footer_message("master-key session extended")

        self.open_input_form_popup(
            schema={
                "title": "Extend master-key session?",
                "message": (
                    f"Your master-key session will lock soon ({remaining_seconds}s remaining)."
                ),
                "fields": [
                    {
                        "name": "extend",
                        "label": "Keep session unlocked",
                        "kind": "select",
                        "required": True,
                        "options": ["yes", "no"],
                        "value": "yes",
                    }
                ],
                "submit_label": "Apply",
                "cancel_label": "Lock now",
            },
            on_done=_done,
        )

    def _lock_master_session(self, message: str) -> None:
        if self._services is None or "secrets.store" not in self._services:
            return
        store = self._services.get("secrets.store")
        lock = getattr(store, "lock", None)
        if callable(lock):
            lock()
        if self._active_app is not None:
            self._active_app.set_locked_mode(True)
            self._active_app.set_footer_message(message)
            if not self._active_app.has_screen("login-page"):
                needs_setup = bool(getattr(store, "needs_master_key_setup", lambda: False)())
                self._active_app.open_login_page(needs_setup)

    def _request_tui_restart(self) -> None:
        self._restart_requested = True
        if self._active_app is not None and hasattr(self._active_app, "exit"):
            self._active_app.exit()

    def register_capability(self, extension_id: str, capability: str, handler) -> None:
        key = capability.strip()
        if not key:
            raise ValueError("capability name is required")
        if key in self._capability_handlers:
            owner, _ = self._capability_handlers[key]
            raise ValueError(f"capability already registered by {owner}: {key}")
        self._capability_handlers[key] = (extension_id, handler)

    def invoke_capability(self, capability: str, payload: dict[str, object]) -> dict[str, object]:
        if capability not in self._capability_handlers:
            raise KeyError(f"unknown capability: {capability}")
        _owner, handler = self._capability_handlers[capability]
        result = handler(dict(payload))
        if not isinstance(result, dict):
            raise TypeError("capability handler must return dict[str, object]")
        return result

    def set_extension_state(self, extension_id: str, key: str, value: object) -> None:
        bucket = self._extension_state.setdefault(extension_id, {})
        bucket[key] = value

    def get_extension_state(
        self,
        extension_id: str,
        key: str,
        default: object | None = None,
    ) -> object | None:
        return self._extension_state.get(extension_id, {}).get(key, default)

    def clear_extension_state(self, extension_id: str, key: str | None = None) -> None:
        if extension_id not in self._extension_state:
            return
        if key is None:
            del self._extension_state[extension_id]
            return
        self._extension_state[extension_id].pop(key, None)

    def set_status_contribution(
        self,
        extension_id: str,
        slot: str,
        text: str,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        if slot not in self._status_layout.VALID_SLOTS:
            raise ValueError(f"invalid footer slot: {slot}")
        key = (extension_id, slot)
        self._status_contributions[key] = StatusContribution(
            extension_id=extension_id,
            slot=slot,
            text=text,
            priority=int(priority),
            context=context,
        )
        self.logs.append_runtime_entry(
            logger="brave.tui.status",
            level="INFO",
            message=(f"[status:set] extension={extension_id} slot={slot} text={text}"),
        )
        self._sync_app_chrome()

    def clear_status_contribution(self, extension_id: str, slot: str | None = None) -> None:
        keys = [
            key
            for key in self._status_contributions
            if key[0] == extension_id and (slot is None or key[1] == slot)
        ]
        for key in keys:
            current = self._status_contributions.get(key)
            current_text = current.text if current is not None else ""
            self.logs.append_runtime_entry(
                logger="brave.tui.status",
                level="INFO",
                message=(
                    f"[status:clear] extension={extension_id} slot={key[1]} text={current_text}"
                ),
            )
            del self._status_contributions[key]
        self._sync_app_chrome()

    def status_contributions(self) -> list[StatusContribution]:
        return list(self._status_contributions.values())

    def set_status_icon(
        self,
        extension_id: str,
        icon_id: str,
        icon: str,
        value: str,
        tooltip: str,
        active: bool = True,
        priority: int = 0,
        context: str = "global",
    ) -> None:
        clean_tooltip = str(tooltip).strip()
        if not clean_tooltip:
            raise ValueError("footer icon tooltip is required")
        key = (extension_id, icon_id)
        self._status_icons[key] = FooterIconContribution(
            extension_id=extension_id,
            icon_id=str(icon_id),
            icon=str(icon).strip(),
            value=str(value).strip(),
            tooltip=clean_tooltip,
            active=bool(active),
            priority=int(priority),
            context=context,
        )
        self.logs.append_runtime_entry(
            logger="brave.tui.status",
            level="INFO",
            message=(
                f"[status:icon:set] extension={extension_id} icon={icon_id} active={active} "
                f"value={value} tooltip={clean_tooltip}"
            ),
        )
        self._sync_app_chrome()

    def clear_status_icon(self, extension_id: str, icon_id: str | None = None) -> None:
        keys = [
            key
            for key in self._status_icons
            if key[0] == extension_id and (icon_id is None or key[1] == icon_id)
        ]
        for key in keys:
            current = self._status_icons.get(key)
            tooltip = current.tooltip if current is not None else ""
            self.logs.append_runtime_entry(
                logger="brave.tui.status",
                level="INFO",
                message=(
                    f"[status:icon:clear] extension={extension_id} icon={key[1]} tooltip={tooltip}"
                ),
            )
            del self._status_icons[key]
        self._sync_app_chrome()

    def status_icons(self) -> list[FooterIconContribution]:
        return list(self._status_icons.values())

    def push_notification(
        self,
        severity: str,
        source: str,
        text: str,
        action_command: str | None = None,
    ) -> str:
        notification_id = self.notifications.add(
            severity=severity,
            source=source,
            text=text,
            action_command=action_command,
        )
        self.logs.append_runtime_entry(
            logger="brave.tui.notifications",
            level=str(severity or "INFO").upper(),
            message=(
                f"[notification:push] id={notification_id} source={source} "
                f"action={action_command or '-'} text={text}"
            ),
        )
        self.refresh_unread_count()
        return notification_id

    def refresh_unread_count(self) -> None:
        unread = self.notifications.unread_count()
        app = self._active_app
        if app is None:
            return
        self._call_on_app_thread(app.set_unread_count, unread)
        runtime_center = self._runtime_center_text()
        set_runtime_center = getattr(app, "set_footer_runtime_center", None)
        if callable(set_runtime_center):
            self._call_on_app_thread(set_runtime_center, runtime_center)

    def _call_on_app_thread(self, callback, *args, **kwargs):  # noqa: ANN001
        app = self._active_app
        if app is None:
            return callback(*args, **kwargs)
        call_from_thread = getattr(app, "call_from_thread", None)
        if callable(call_from_thread):
            try:
                return call_from_thread(callback, *args, **kwargs)
            except RuntimeError:
                pass
        return callback(*args, **kwargs)

    def open_auth_device_popup(
        self,
        title: str,
        message: str,
        cancel_event,
        user_code: str = "",
        verification_url: str = "",
    ) -> None:
        if self._active_app is None:
            return
        self._active_app.open_auth_device_popup(
            title,
            message,
            cancel_event,
            user_code=user_code,
            verification_url=verification_url,
        )

    def close_auth_device_popup(self) -> None:
        if self._active_app is None:
            return
        self._active_app.close_auth_device_popup()

    def open_auth_mode_popup(
        self,
        provider: str,
        auth_type: str,
        message: str,
        result_holder,
        done_event,
    ) -> None:
        if self._active_app is None:
            return
        self._active_app.open_auth_mode_popup(
            provider=provider,
            auth_type=auth_type,
            message=message,
            result_holder=result_holder,
            done_event=done_event,
        )

    def close_auth_mode_popup(self) -> None:
        if self._active_app is None:
            return
        self._active_app.close_auth_mode_popup()

    def open_auth_credentials_popup(
        self,
        provider: str,
        default_auth_type: str,
        message: str,
        result_holder,
        done_event,
    ) -> None:
        if self._active_app is None:
            return
        self._active_app.open_auth_credentials_popup(
            provider=provider,
            default_auth_type=default_auth_type,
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
        if self._active_app is None:
            return
        self._active_app.open_input_form_popup(
            schema=schema,
            on_done=on_done,
            validator=validator,
        )

    def show_workspace_markdown_page(
        self,
        title: str,
        markdown: str,
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._render_workspace(
            "render_workspace_markdown",
            title=title,
            markdown=markdown,
            previous_command=previous_command,
            next_command=next_command,
        )

    def show_workspace_layout_page(
        self,
        title: str,
        layout: dict[str, object],
        next_command: str = "",
        previous_command: str = "",
    ) -> None:
        self._render_workspace(
            "render_workspace_layout",
            title=title,
            layout=layout,
            previous_command=previous_command,
            next_command=next_command,
        )

    def _render_workspace(self, method_name: str, **kwargs: Any) -> None:
        app = self._active_app
        if app is None:
            return
        renderer = getattr(app, method_name, None)
        if not callable(renderer):
            return
        renderer(**kwargs)

    def close_input_form_popup(self) -> None:
        if self._active_app is None:
            return
        self._active_app.close_input_form_popup()

    def set_command_center_visible(self, visible: bool) -> None:
        if self._active_app is None:
            return
        self._active_app.set_workspace_command_center_visible(bool(visible))

    def _register_builtin_commands(self) -> None:
        def safe_register(**kwargs: Any) -> None:
            kwargs["man_page"] = kwargs.get("man_page") or ""
            self.commands.register(**kwargs)

        registrar = TuiBuiltinCommandRegistrar(
            command_registry=SimpleNamespace(register=safe_register),
            help_loader=self._load_help_markdown,
        )
        registrar.register_all(self)

    def _status(self) -> str:
        if self.persistence.degraded_mode:
            return "runtime degraded: persistence unavailable"
        resumable = len(self.persistence.list_resumable())
        unread = self.notifications.unread_count()
        return f"runtime healthy; resumable workflows={resumable}; unread={unread}"

    def _cancel(self, app: object) -> str:
        self.surfaces.clear_all()
        if hasattr(app, "clear_workspace"):
            app.clear_workspace()
        if hasattr(app, "set_locked_mode"):
            app.set_locked_mode(False)
        return "cancel acknowledged"

    def _help(self, app: object) -> str:
        if hasattr(app, "action_command_help"):
            app.action_command_help()
        return "help opened"

    def _quit(self, app: object) -> str:
        if hasattr(app, "exit"):
            app.exit()
        return "bye"

    def _login(self, app: object, args: list[str]) -> str:
        if len(args) != 1:
            return "usage: /login <provider>"

        if self._services is None or "auth" not in self._services:
            return "auth service unavailable"

        provider = self._resolve_login_provider(args[0].strip())
        if provider is None:
            return f"unknown provider: {args[0].strip()}"
        return self._login_provider(provider, app)

    def command_argument_suggestions(
        self,
        command_token: str,
        suffix_text: str,
    ) -> list[tuple[str, str]]:
        if command_token != "/login":  # noqa: S105 - slash command identifier, not a credential.
            return []
        if " " in suffix_text.strip():
            return []

        typed = suffix_text.strip().casefold()
        suggestions: list[tuple[str, str]] = []
        for provider in self._auth_provider_names():
            if typed and not provider.casefold().startswith(typed):
                continue
            suggestions.append((f"/login {provider}", "Auth provider"))
        return suggestions

    def unlock_master_key(
        self,
        master_key: str,
        confirmation: str | None = None,
    ) -> str:
        if self._services is None or "secrets.store" not in self._services:
            return "secrets service unavailable"

        store = self._services.get("secrets.store")
        unlock = getattr(store, "unlock", None)
        if not callable(unlock):
            return "secrets store does not support runtime login"

        raw = master_key.strip()
        if not raw:
            return "master key cannot be empty"

        if bool(getattr(store, "unlocked", False)):
            return "master key accepted"

        try:
            if confirmation is None:
                unlock(raw)
            else:
                unlock(raw, confirm_master_key=confirmation)
        except TypeError:
            unlock(raw)
        except (InvalidSecretStoreError, ValueError) as exc:
            self._log_exception(
                logger_name="brave.tui.auth",
                message="master-key login failed",
                exc=exc,
            )
            return f"login failed: {exc}"
        self._session_warning_open = False
        if self._active_app is not None:
            self._active_app.set_locked_mode(False)
        return "master key accepted"

    def _auth_provider_names(self) -> tuple[str, ...]:
        if self._services is None or "auth" not in self._services:
            return ()

        auth_client = self._services.get("auth")
        names: list[str] = []

        providers = getattr(auth_client, "_providers", None)
        if isinstance(providers, dict):
            names.extend(str(name).strip() for name in providers)

        public_providers = getattr(auth_client, "providers", None)
        if isinstance(public_providers, dict):
            names.extend(str(name).strip() for name in public_providers)

        list_providers = getattr(auth_client, "list_providers", None)
        if callable(list_providers):
            provided = list_providers()
            if isinstance(provided, (list, tuple, set)):
                names.extend(str(name).strip() for name in provided)

        unique: list[str] = []
        for name in names:
            if not name:
                continue
            if name not in unique:
                unique.append(name)
        return tuple(unique)

    def _resolve_login_provider(self, raw: str) -> str | None:
        candidate = raw.strip()
        if not candidate:
            return None

        providers = self._auth_provider_names()
        if not providers:
            return None

        canonical = {provider.casefold(): provider for provider in providers}
        return canonical.get(candidate.casefold())

    def _login_provider(self, provider: str, app: object) -> str:
        if self._services is None or "auth" not in self._services:
            return "auth service unavailable"
        auth_client = self._services.get("auth")
        token_getter = getattr(auth_client, "get_access_token", None)
        if not callable(token_getter):
            return "auth service does not support provider login"

        call_from_thread = getattr(app, "call_from_thread", None)
        if callable(call_from_thread):
            self._set_footer_status_message(
                app,
                f"login started for provider '{provider}'",
            )
            worker = threading.Thread(
                target=self._run_provider_login_worker,
                args=(provider, app, token_getter),
                daemon=True,
            )
            worker.start()
            return f"provider login started: {provider}"
        return self._login_provider_sync(provider, app, token_getter)

    def _run_provider_login_worker(
        self,
        provider: str,
        app: object,
        token_getter,
    ) -> None:  # noqa: ANN001
        result = self._login_provider_sync(provider, app, token_getter)
        self._set_footer_status_message(app, result)

    def _login_provider_sync(self, provider: str, app: object, token_getter) -> str:  # noqa: ANN001
        try:
            token_getter(provider, app=app)
        except ValueError as exc:
            message = str(exc)
            level = "WARNING" if "cancelled" in message.lower() else "ERROR"
            self.logs.append_runtime_entry(
                logger="brave.tui.auth",
                level=level,
                message=f"provider login failed for '{provider}': {message}",
            )
            if "cancelled" in message.lower():
                return f"login cancelled for provider '{provider}'"
            return f"login failed for provider '{provider}': {message}"
        except (KeyError, TypeError) as exc:
            self._log_exception(
                logger_name="brave.tui.auth",
                message=f"provider login failed for '{provider}'",
                exc=exc,
            )
            return f"login failed for provider '{provider}': {exc}"
        return f"provider login accepted: {provider}"

    def _set_footer_status_message(self, app: object, message: str) -> None:
        setter = getattr(app, "set_footer_message", None)
        if not callable(setter):
            return
        call_from_thread = getattr(app, "call_from_thread", None)
        if callable(call_from_thread):
            try:
                call_from_thread(setter, message)
                return
            except RuntimeError:
                pass
        setter(message)

    def _resume(self, app: object) -> str:
        resumable = self.persistence.list_resumable()
        if not resumable:
            return "no resumable workflows"
        self._resume_screen = ResumeScreen(resumable)
        if hasattr(app, "push_screen"):
            app.push_screen(self._resume_screen)
        return f"resume screen open ({len(resumable)} candidate(s))"

    def _discard(self, app: object, args: list[str]) -> str:
        if len(args) < 2 or args[1].lower() != "confirm":
            target = args[0] if args else "<workflow-id>"
            self._pending_discard_id = target
            return f"confirm discard: /discard {target} confirm"

        workflow_id = args[0] if args else self._pending_discard_id
        if not workflow_id or workflow_id == "<workflow-id>":
            return "workflow id required"
        removed = self.persistence.discard(workflow_id)
        self._pending_discard_id = None
        if removed:
            return f"discarded workflow {workflow_id}"
        return f"workflow not found: {workflow_id}"

    def _logs(self, app: object) -> str:
        entries = self.logs.list_items()
        if hasattr(app, "open_logs_page"):
            app.open_logs_page(entries, detail_loader=self._read_general_file_log_entries)
        elif hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup("BRAVE Runtime Logs", self._logs_fallback_markdown(entries))

        return f"logs: {len(entries)} item(s)"

    def _logs_fallback_markdown(self, entries: list[dict[str, str]]) -> str:
        if not entries:
            return "No BRAVE logs captured yet."

        sections = ["# BRAVE Runtime Logs", ""]
        for item in reversed(entries[-50:]):
            timestamp = str(item.get("timestamp", "-"))
            level = str(item.get("level", "-"))
            logger = str(item.get("logger", "-"))
            message = str(item.get("message", ""))
            sections.append(f"- [{timestamp}] [{level}] {logger}: {message}")
        return "\n".join(sections)

    def _read_general_file_log_entries(self) -> list[dict[str, str]]:
        path = self._general_file_log_path()
        if not path.is_file():
            return []

        try:
            with path.open(encoding="utf-8", errors="replace") as stream:
                tail = deque(stream, maxlen=2000)
        except OSError as exc:
            message = f"failed to read file logs from '{path}': {exc}"
            _log.warning(message)
            self.logs.append_runtime_entry(
                logger="brave.tui.logs",
                level="ERROR",
                message=message,
            )
            return [
                {
                    "timestamp": "-",
                    "level": "ERROR",
                    "logger": "brave.filelog",
                    "message": message,
                }
            ]

        entries: list[dict[str, str]] = []
        for raw_line in tail:
            line = raw_line.rstrip("\n")
            parsed = self._parse_file_log_line(line)
            entries.append(parsed)
        return entries

    def _general_file_log_path(self) -> Path:
        configured_general = str(
            self._general_config.get("general.log.file.path", "") or ""
        ).strip()
        configured = configured_general
        if not configured:
            configured = self._GENERAL_FILE_LOG_DEFAULT

        return Path(configured).expanduser()

    def _parse_file_log_line(self, line: str) -> dict[str, str]:
        match = self._FILE_LOG_LINE_RE.match(line)
        if match is None:
            return {
                "timestamp": "-",
                "level": "INFO",
                "logger": "brave.filelog",
                "message": line.strip(),
            }
        return {
            "timestamp": match.group("timestamp"),
            "level": match.group("level"),
            "logger": match.group("logger").strip(),
            "message": match.group("message"),
        }

    def _notifications(self, app: object) -> str:
        entries = self.notifications.list_items()
        app.open_notifications_page(
            entries,
            on_toggle_read=self._set_notification_read,
            on_action_requested=self._notification_action_requested,
        )

        if not entries:
            if self._active_app is not None:
                self._active_app.set_footer_message("no notifications")
            return "no notifications"

        self.notification_center.open()
        if self._active_app is not None:
            self._active_app.set_footer_message(f"notifications: {len(entries)} item(s)")
        return f"notifications: {len(entries)} item(s)"

    def _set_notification_read(self, notification_id: str, read: bool) -> bool:
        changed = self.notifications.set_read(notification_id, read)
        if changed:
            self.refresh_unread_count()
        return changed

    def _notification_action_requested(self, command: str) -> str:
        chunks = command.strip().split()
        if not chunks:
            return "notification action ignored: empty command"
        root = chunks[0]
        if not root.startswith("/"):
            return "notification action ignored: command must start with '/'"

        args = chunks[1:]
        locked_mode = bool(getattr(self._active_app, "locked_mode", False))
        try:
            message = self.commands.execute(
                command=root,
                app=self._active_app or object(),
                args=args,
                locked_mode=locked_mode,
            )
        except KeyError:
            return f"notification action ignored: unknown command {root}"
        except PermissionError:
            return f"notification action blocked in locked mode: {root}"
        if message is None:
            return f"notification action executed: {root}"
        return str(message)

    def _reload(self, app: object, args: list[str]) -> str:
        if not args or args[0].strip().lower() != "confirm":
            return "warning: /reload may re-register extension commands; run /reload confirm"

        if self.runtime_workers.running_count() > 0:
            return self._queue_reload_while_busy()

        summary = self._reload_extensions_now()
        self._request_tui_restart()
        return f"{summary}; restarting tui"

    def _queue_reload_while_busy(self) -> str:
        workers = self.runtime_workers.running_count()
        if self._active_app is not None:
            self._active_app.set_footer_message(
                "reload waiting: "
                f"{workers} active worker(s); "
                "reload starts when processing completes"
            )
            self._active_app.set_footer_runtime_center("reload:waiting")
        if not self._reload_pending:
            self._reload_pending = True
            asyncio.create_task(self._reload_when_idle())
        return f"reload queued: waiting for {workers} active worker(s)"

    async def _reload_when_idle(self) -> None:
        try:
            await self.runtime_workers.wait_for_idle()
            summary = self._reload_extensions_now()
            if self._active_app is not None:
                self._active_app.set_footer_message(f"{summary}; restarting tui")
            self._request_tui_restart()
        except Exception as exc:  # noqa: BLE001 - runtime boundary
            self._log_exception(
                logger_name="brave.tui.reload",
                message="reload while idle failed",
                exc=exc,
            )
            if self._active_app is not None:
                self._active_app.set_footer_message(f"reload failed: {exc}")
        finally:
            self._reload_pending = False

    def _reload_extensions_now(self) -> str:  # noqa: C901, PLR0912, PLR0915
        sources = self._recorded_extension_sources()
        if not sources:
            return "reload complete: no recorded sources"

        registry = self._extension_registry()
        if registry is None:
            registry = ExtensionRegistry()
            if self._services is not None and "engine.registry" not in self._services:
                self._services.add("engine.registry", registry)

        discovered_manifests: list[object] = []
        failed_sources: list[str] = []
        for source in sources:
            try:
                source_manifests = self._discover_manifests_from_source(source, registry)
            except Exception as exc:  # noqa: BLE001 - runtime boundary
                failed_sources.append(source)
                self._log_exception(
                    logger_name="brave.tui.reload",
                    message=f"source discovery failed for '{source}'",
                    exc=exc,
                )
                continue
            discovered_manifests.extend(source_manifests)

        added: list[str] = []
        reloaded: list[str] = []
        failed_loads: list[str] = []
        seen_names: set[str] = set()
        disabled = self._disabled_extensions()
        for extension_name in tuple(disabled):
            self._remove_extension_from_registry(extension_name)
        for manifest in discovered_manifests:
            name = getattr(manifest, "name", "")
            if not name or name in seen_names:
                continue
            seen_names.add(name)
            if name in disabled:
                continue
            try:
                was_registered = registry.has(name)
                if was_registered:
                    self._remove_extension_from_registry(name)
                self._hot_load_extension(manifest)
                registry.register(manifest)
                if was_registered:
                    reloaded.append(name)
                else:
                    added.append(name)
            except Exception as exc:  # noqa: BLE001 - runtime boundary
                failed_loads.append(f"{name} ({exc})")
                self._log_exception(
                    logger_name="brave.tui.reload",
                    message=f"extension load failed for '{name}'",
                    exc=exc,
                )

        failure_count = len(failed_sources) + len(failed_loads)
        loaded_count = len(added) + len(reloaded)
        if failure_count and loaded_count:
            summary = f"reload complete: loaded {loaded_count} extension(s), failed {failure_count}"
            self.logs.append_runtime_entry(
                logger="brave.tui.reload",
                level="WARNING",
                message=summary,
            )
            return summary
        if failure_count:
            summary = f"reload failed: {failure_count} extension(s) could not be loaded"
            self.logs.append_runtime_entry(
                logger="brave.tui.reload",
                level="ERROR",
                message=summary,
            )
            return summary
        if not added and not reloaded:
            summary = "reload complete: no new extensions found"
            self.logs.append_runtime_entry(
                logger="brave.tui.reload",
                level="INFO",
                message=summary,
            )
            return summary
        if added and reloaded:
            summary = (
                "reload complete: "
                f"added {len(added)} extension(s), reloaded {len(reloaded)} extension(s)"
            )
        elif added:
            summary = f"reload complete: added {len(added)} extension(s)"
        else:
            summary = f"reload complete: reloaded {len(reloaded)} extension(s)"
        self.logs.append_runtime_entry(
            logger="brave.tui.reload",
            level="INFO",
            message=summary,
        )
        return summary

    def _discover_manifests_from_source(self, source: str, registry) -> list[object]:  # noqa: ANN001
        try:
            discovered = self._core_bridge.build_extension_registry([source])
            return [discovered.get(name) for name in discovered.names]
        except Exception as exc:
            self._log_exception(
                logger_name="brave.tui.reload",
                message=f"source resolution fell back for '{source}'",
                exc=exc,
            )
            return self._discover_local_manifests(source, registry)

    def _discover_local_manifests(self, source: str, registry) -> list[object]:  # noqa: ANN001
        source_path = self._source_to_local_path(source)
        if source_path is None:
            raise ValueError(f"source discovery failed: {source}")

        manifests = discover_extensions([source_path])
        if not manifests:
            raise ValueError(f"source contains no extension manifest: {source}")

        available = {manifest.name for manifest in manifests}
        result: list[object] = []
        for manifest in manifests:
            if self._dependencies_satisfied(manifest, registry, available):
                result.append(manifest)
        if not result:
            if self._services is not None:
                # Runtime services may already satisfy providers even when the registry
                # doesn't yet contain dependency manifests during startup reload.
                return manifests
            raise ValueError(f"source dependencies unresolved: {source}")
        return result

    def _dependencies_satisfied(self, manifest, registry, available: set[str]) -> bool:  # noqa: ANN001
        specs = getattr(manifest, "dependency_specs", ()) or ()
        for spec in specs:
            dependency_name = getattr(spec, "name", "")
            if not dependency_name:
                continue
            if dependency_name in available:
                continue
            if registry is not None and registry.has(dependency_name):
                continue
            return False
        return True

    def _source_to_local_path(self, source: str) -> Path | None:
        raw = source.strip()
        if not raw:
            return None

        def _coerce_local_candidate(candidate: str) -> Path | None:
            path = Path(candidate).expanduser().resolve()
            if path.is_dir():
                return path
            if path.is_file() and path.suffix.lower() in {".whl", ".zip"}:
                installer = ExtensionSourceInstaller(self._managed_extensions_root())
                installed = installer.install(f"local:{path}")
                if installed.startswith("local:"):
                    installed_path = installed.split(":", 1)[1].strip()
                    return Path(installed_path).expanduser().resolve()
            return path

        if raw.startswith("local:"):
            candidate = raw.split(":", 1)[1].strip()
            if not candidate:
                return None
            return _coerce_local_candidate(candidate)
        if ":" in raw:
            return None
        return _coerce_local_candidate(raw)

    def _context_services_for_hot_load(self):  # noqa: ANN001 - service-registry protocol
        if self._services is None:
            return None
        if not isinstance(self._services, ServiceRegistry):
            return self._services

        snapshot = ServiceRegistry()
        for name, service in self._services.items():
            snapshot.add(name, service)
        if "tui.sdk" not in snapshot:
            snapshot.add("tui.sdk", self.extension_sdk())
        return snapshot

    def _hot_load_extension(self, manifest) -> None:  # noqa: ANN001 - manifest protocol
        before_commands = set(self.commands.all())
        extension = load_extension(manifest)
        defaults = self._read_extension_defaults(manifest)
        overrides = self._read_extension_overrides(manifest.name)
        merged = dict(defaults)
        merged.update(overrides)
        extension.on_initialize(config=merged)

        context = EngineContext(
            name=manifest.name,
            config=Config(values={}, sources={}),
            bus=self._core_bridge.create_bus(),
            services=self._context_services_for_hot_load(),
        )

        provided = dict(extension.provide_services(context) or {})
        if self._services is not None:
            for service_name, instance in provided.items():
                if service_name not in self._services:
                    self._services.add(service_name, instance)

        extension.run(context)
        self._hot_loaded_extensions[manifest.name] = extension
        after_commands = set(self.commands.all())
        registered = after_commands - before_commands
        if registered:
            self._extension_commands[manifest.name] = registered

    def _extensions_list(self, app: object) -> str:
        entries = self._installed_extensions()
        sources = self._recorded_extension_sources()

        if hasattr(app, "open_extensions_page"):
            app.open_extensions_page(entries, sources)
            return f"extensions: {len(entries)} loaded, {len(sources)} source(s)"

        lines = ["# Installed Extensions", ""]
        if entries:
            for row in entries:
                lines.append(f"- **{row['name']}** v{row['version']}")
                lines.append(f"  {row['description']}")
                lines.append(f"  `{row['entry_point']}`")
        else:
            lines.append("No loaded extensions discovered.")

        lines.extend(["", "## Recorded Sources", ""])
        if sources:
            for source in sources:
                lines.append(f"- `{source}`")
        else:
            lines.append("No extension sources recorded.")

        lines.extend(
            [
                "",
                (
                    "Use `/extension:install <local:path|git:url|pypi:package>` "
                    "to record a new source."
                ),
                "Use `/extension:settings` to inspect loaded extension defaults.",
            ]
        )
        if hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup("Installed Extensions", "\n".join(lines))

        return f"extensions: {len(entries)} loaded, {len(sources)} source(s)"

    def _extensions_settings(self, app: object, args: list[str]) -> str:
        entries = self._installed_extensions()
        sources = self._recorded_extension_sources()
        if args:
            selected = args[0].strip()
            if self._is_general_extension_name(selected):
                return self._open_general_settings(app)

        user_extensions = [
            entry for entry in entries if not self._is_general_extension_name(entry["name"])
        ]
        if not user_extensions:
            self._show_no_user_extensions_settings(app, sources)
            return "choose extension: /extension:settings general"

        if not args:
            self._show_settings_selector(app, entries)
            return "choose extension: /extension:settings <name>"

        selected = args[0].strip()
        manifest = self._manifest_by_name(selected)
        if manifest is None:
            return f"unknown extension: {selected}"
        return self._open_manifest_settings(app, manifest)

    def _open_general_settings(self, app: object) -> str:
        defaults = self._general_setting_defaults()
        overrides = self._read_general_overrides()
        descriptions = self._general_setting_descriptions(defaults, overrides)
        if hasattr(app, "open_extension_settings_page"):
            app.open_extension_settings_page(
                extension_name=self._GENERAL_EXTENSION_NAME,
                version=self._GENERAL_EXTENSION_VERSION,
                entry_point=self._GENERAL_EXTENSION_ENTRY_POINT,
                defaults=defaults,
                overrides=overrides,
                descriptions=descriptions,
            )
            return f"settings opened: {self._GENERAL_EXTENSION_NAME}"
        markdown = self._general_settings_markdown()
        if hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup("Settings: general", markdown)
        return f"settings opened: {self._GENERAL_EXTENSION_NAME}"

    def _show_no_user_extensions_settings(self, app: object, sources: list[str]) -> None:
        lines = [
            "# Extension Settings",
            "",
            "No loaded extensions discovered beyond framework settings.",
            "",
            "You can still configure framework settings via `/extension:settings general`.",
        ]
        if sources:
            lines.extend(["", "Recorded sources:", ""])
            for source in sources:
                lines.append(f"- `{source}`")
        else:
            lines.extend(["", "No extension sources recorded yet."])
        if hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup("Extension Settings", "\n".join(lines))

    def _show_settings_selector(self, app: object, entries: list[dict[str, str]]) -> None:
        lines = [
            "# Extension Settings",
            "",
            "Select one extension by running:",
            "",
            "`/extension:settings <extension-name>`",
            "",
            "Installed:",
        ]
        for row in entries:
            lines.append(f"- `{row['name']}` v{row['version']}")
        if hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup("Extension Settings", "\n".join(lines))

    def _open_manifest_settings(self, app: object, manifest) -> str:
        defaults = self._read_extension_defaults(manifest)
        overrides = self._read_extension_overrides(manifest.name)
        descriptions = self._read_extension_setting_descriptions(
            manifest,
            defaults,
            overrides,
        )
        if hasattr(app, "open_extension_settings_page"):
            app.open_extension_settings_page(
                extension_name=manifest.name,
                version=manifest.version,
                entry_point=manifest.entry_point,
                defaults=defaults,
                overrides=overrides,
                descriptions=descriptions,
            )
            return f"settings opened: {manifest.name}"
        markdown = self._extension_settings_markdown(manifest)
        if hasattr(app, "show_markdown_popup"):
            app.show_markdown_popup(f"Settings: {manifest.name}", markdown)
        return f"settings opened: {manifest.name}"

    def _extensions_set(self, args: list[str]) -> str:
        if len(args) < 3:
            return "usage: /extension:set <name> <key> <value>"

        extension_name = args[0].strip()
        key = args[1].strip()
        raw_value = " ".join(args[2:]).strip()
        if not extension_name or not key:
            return "extension name and key are required"
        if key == "...":
            return "invalid settings key"

        if self._is_general_extension_name(extension_name):
            defaults = self._general_setting_defaults()
        else:
            manifest = self._manifest_by_name(extension_name)
            if manifest is None:
                return f"unknown extension: {extension_name}"
            defaults = self._read_extension_defaults(manifest)
        try:
            parsed = yaml.safe_load(raw_value)
        except yaml.YAMLError as exc:
            self._log_exception(
                logger_name="brave.tui.settings",
                message=f"settings parse failed for '{extension_name}:{key}'",
                exc=exc,
            )
            return f"settings validation failed: {exc}"
        return self.save_extension_setting(
            extension_name=extension_name,
            key=key,
            value=parsed,
            defaults=defaults,
            defer_reload=False,
        )

    def _extensions_reset(self, args: list[str]) -> str:
        if len(args) < 2:
            return "usage: /extension:reset <name> <key>"

        extension_name = args[0].strip()
        key = args[1].strip()
        if not extension_name or not key:
            return "extension name and key are required"

        manifest = self._manifest_by_name(extension_name)
        if manifest is None and not self._is_general_extension_name(extension_name):
            return f"unknown extension: {extension_name}"

        return self.reset_extension_setting(
            extension_name=extension_name,
            key=key,
            defer_reload=False,
        )

    def save_extension_setting(
        self,
        extension_name: str,
        key: str,
        value: object,
        *,
        defer_reload: bool,
        defaults: dict[str, object] | None = None,
    ) -> str:
        if self._is_general_extension_name(extension_name):
            default_values = defaults if defaults is not None else self._general_setting_defaults()
        else:
            manifest = self._manifest_by_name(extension_name)
            if manifest is None:
                return f"unknown extension: {extension_name}"
            default_values = (
                defaults if defaults is not None else self._read_extension_defaults(manifest)
            )
        try:
            self._validate_extension_setting_type(default_values, key, value)
        except (ValueError, TypeError, yaml.YAMLError) as exc:
            self._log_exception(
                logger_name="brave.tui.settings",
                message=f"settings validation failed for '{extension_name}:{key}'",
                exc=exc,
            )
            return f"settings validation failed: {exc}"

        if self._is_general_extension_name(extension_name):
            overrides = self._read_general_overrides()
            overrides[key] = value
            self._write_general_overrides(overrides)
        else:
            overrides = self._read_extension_overrides(extension_name)
            overrides[key] = value
            self._write_extension_overrides(extension_name, overrides)
        return self._after_settings_change(extension_name, key, "saved", defer_reload=defer_reload)

    def reset_extension_setting(
        self,
        extension_name: str,
        key: str,
        *,
        defer_reload: bool,
    ) -> str:
        manifest = self._manifest_by_name(extension_name)
        if manifest is None and not self._is_general_extension_name(extension_name):
            return f"unknown extension: {extension_name}"
        if self._is_general_extension_name(extension_name):
            overrides = self._read_general_overrides()
        else:
            overrides = self._read_extension_overrides(extension_name)
        if key in overrides:
            del overrides[key]
            if self._is_general_extension_name(extension_name):
                self._write_general_overrides(overrides)
            else:
                self._write_extension_overrides(extension_name, overrides)
        return self._after_settings_change(extension_name, key, "reset", defer_reload=defer_reload)

    def _after_settings_change(
        self,
        extension_name: str,
        key: str,
        verb: str,
        *,
        defer_reload: bool = False,
    ) -> str:
        if defer_reload:
            self._settings_reload_staged = True
            return (
                f"{verb} setting {extension_name}.{key}; "
                "reload check pending until settings popup closes"
            )
        if self.runtime_workers.running_count() > 0:
            self._queue_settings_reload_notification()
            return (
                f"{verb} setting {extension_name}.{key}; "
                "reload reminder will be posted when active work completes"
            )

        summary = self._reload_extensions_now()
        self._request_tui_restart()
        return f"{verb} setting {extension_name}.{key}; {summary}; restarting tui"

    def finalize_settings_changes(self) -> str:
        if not self._settings_reload_staged:
            return "no pending settings changes"
        self._settings_reload_staged = False

        if self.runtime_workers.running_count() > 0:
            self._queue_settings_reload_notification()
            return "settings changed; reload reminder will be posted when active work completes"

        summary = self._reload_extensions_now()
        self._request_tui_restart()
        return f"settings changed; {summary}; restarting tui"

    def _queue_settings_reload_notification(self) -> None:
        if self._settings_reload_notification_pending:
            return
        self._settings_reload_notification_pending = True
        task = self._create_background_task(self._notify_settings_reload_when_idle)
        if task is None:
            self._settings_reload_notification_pending = False
            self.push_notification(
                severity="warning",
                source="settings",
                text=(
                    "settings changed while work is active; run /reload confirm "
                    "after active tasks complete"
                ),
                action_command="/reload confirm",
            )

    async def _notify_settings_reload_when_idle(self) -> None:
        try:
            await self.runtime_workers.wait_for_idle()
            self.push_notification(
                severity="warning",
                source="settings",
                text="settings changed; run /reload confirm to apply updates",
                action_command="/reload confirm",
            )
            if self._active_app is not None:
                self._active_app.set_footer_message(
                    "settings updated; run /reload confirm to apply updates"
                )
        finally:
            self._settings_reload_notification_pending = False

    def _updates_install(self, args: list[str]) -> str:
        if not args:
            return self._updates_install_usage()

        target = args[0].strip().lower()
        if target == "cli":
            tag, cli_error = self._parse_updates_install_cli_args(args)
            if cli_error is not None:
                return cli_error
            return self._install_cli_update(tag)

        if target == "extension":
            extension_name, version, extension_error = (
                self._parse_updates_install_extension_args(args)
            )
            if extension_error is not None:
                return extension_error
            return self._install_extension_update(extension_name, version)

        return self._updates_install_usage()

    @staticmethod
    def _updates_install_usage() -> str:
        return "usage: /updates:install <cli|extension> [args]"

    @staticmethod
    def _parse_updates_install_cli_args(args: list[str]) -> tuple[str, str | None]:
        tag = "latest"
        if len(args) == 3 and args[1] == "--tag":
            tag = args[2].strip()
        elif len(args) > 1:
            return "", "usage: /updates:install cli [--tag <release-tag>]"
        if not tag:
            return "", "release tag cannot be empty"
        return tag, None

    @staticmethod
    def _parse_updates_install_extension_args(
        args: list[str],
    ) -> tuple[str, str, str | None]:
        if len(args) != 3:
            return "", "", "usage: /updates:install extension <name> <version>"
        extension_name = args[1].strip()
        version = args[2].strip()
        if not extension_name or not version:
            return "", "", "extension name and version are required"
        return extension_name, version, None

    def _install_cli_update(self, tag: str) -> str:
        installer = Path(__file__).resolve().parents[4] / "bin" / "install.sh"
        if not installer.is_file():
            return f"install script not found: {installer}"

        command = [str(installer)]
        if tag != "latest":
            command.extend(["--tag", tag])

        result = subprocess.run(  # noqa: S603 - controlled command vector for extension installs.
            command,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "unknown error").strip()
            return f"cli update failed: {detail}"
        return "cli update installed; restart BRAVE to use the new version"

    def _install_extension_update(self, extension_name: str, version: str) -> str:
        package_name = self._extension_update_package_name(extension_name)
        if package_name is None:
            return f"unsupported extension update target: {extension_name}"

        source = f"pypi:{package_name}=={version}"
        return self._extensions_install([source])

    @staticmethod
    def _extension_update_package_name(extension_name: str) -> str | None:
        return {
            "http-client": "brave-extension-http-client",
            "auth": "brave-extension-auth",
            "brave_tui": "brave-extension-brave-tui",
        }.get(extension_name)

    def _extensions_install(self, args: list[str]) -> str:
        if not args:
            return "usage: /extension:install <local:path|git:url|pypi:package>"
        source = " ".join(args).strip()
        if not source:
            return "extension source cannot be empty"

        try:
            persistent_source = self._install_source_to_managed_home(source)
            discovered_names = self._source_extension_names(persistent_source)
        except Exception as exc:  # noqa: BLE001 - runtime boundary
            self._log_exception(
                logger_name="brave.tui.extensions",
                message=f"extension install failed for '{source}'",
                exc=exc,
            )
            return f"extension source validation failed: {exc}"

        store = self._extensions_sources_file()
        existing = []
        if store.is_file():
            existing = [
                line.strip()
                for line in store.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        existing = self._remove_sources_for_extensions(existing, discovered_names)
        if persistent_source not in existing:
            existing.append(persistent_source)
            store.parent.mkdir(parents=True, exist_ok=True)
            store.write_text("\n".join(existing) + "\n", encoding="utf-8")

        if self.runtime_workers.running_count() > 0:
            queued = self._queue_reload_while_busy()
            return f"installed extension source: {persistent_source}; {queued}"

        summary = self._reload_extensions_now()
        self.logs.append_runtime_entry(
            logger="brave.tui.extensions",
            level="INFO",
            message=f"extension source installed: {persistent_source}; {summary}",
        )
        return f"installed extension source: {persistent_source}; {summary}"

    def _extensions_disable(self, args: list[str]) -> str:
        if not args:
            return "usage: /extension:disable <name>"

        extension_name = args[0].strip()
        if not extension_name:
            return "extension name is required"
        if self._is_general_extension_name(extension_name):
            return "cannot disable framework settings entry: general"

        changed = self._set_extension_disabled(extension_name, True)
        removed_registry = self._remove_extension_from_registry(extension_name)
        has_source = self._has_source_for_extension(extension_name)

        if not changed and not removed_registry and not has_source:
            return f"unknown extension: {extension_name}"

        self._request_tui_restart()
        return f"disabled extension {extension_name}; restarting tui"

    def _extensions_enable(self, args: list[str]) -> str:
        if not args:
            return "usage: /extension:enable <name>"

        extension_name = args[0].strip()
        if not extension_name:
            return "extension name is required"
        if self._is_general_extension_name(extension_name):
            return "framework settings entry is always enabled: general"

        changed = self._set_extension_disabled(extension_name, False)
        has_source = self._has_source_for_extension(extension_name)
        in_registry = self._manifest_by_name(extension_name) is not None

        if not changed and not has_source and not in_registry:
            return f"unknown extension: {extension_name}"
        if not changed:
            return f"extension already enabled: {extension_name}"

        self._request_tui_restart()
        return f"enabled extension {extension_name}; restarting tui"

    def _extensions_remove(self, args: list[str]) -> str:
        validation_error, extension_name, mode = self._validate_extensions_remove_args(args)
        if validation_error is not None:
            return validation_error

        removed_sources = self._remove_extension_sources(extension_name)
        removed_registry = self._remove_extension_from_registry(extension_name)
        removed_overrides = (
            self._purge_extension_overrides(extension_name) if mode == "purge" else False
        )
        self._set_extension_disabled(extension_name, False)
        if removed_sources == 0 and not removed_registry and not removed_overrides:
            return f"unknown extension: {extension_name}"

        self._request_tui_restart()
        mode_desc = "purged settings" if mode == "purge" else "kept settings"
        return f"removed extension {extension_name} ({mode_desc}); restarting tui"

    def _validate_extensions_remove_args(
        self, args: list[str]
    ) -> tuple[str | None, str, str]:
        if not args:
            return ("usage: /extension:remove <name> [keep-settings|purge]", "", "")
        extension_name = args[0].strip()
        if not extension_name:
            return ("extension name is required", "", "")
        if self._is_general_extension_name(extension_name):
            return ("cannot remove framework settings entry: general", "", "")
        if len(args) < 2:
            return (
                (
                    "choose removal mode: "
                    f"/extension:remove {extension_name} keep-settings | "
                    f"/extension:remove {extension_name} purge"
                ),
                "",
                "",
            )
        mode = args[1].strip().lower()
        if mode not in {"keep-settings", "purge"}:
            return ("mode must be keep-settings or purge", "", "")
        return (None, extension_name, mode)

    def _remove_extension_sources(self, extension_name: str) -> int:
        sources = self._recorded_extension_sources()
        if not sources:
            return 0

        kept_sources: list[str] = []
        removed_count = 0
        for source in sources:
            discovered = self._source_extension_names(source)
            if extension_name in discovered:
                removed_count += 1
                self._remove_managed_source_path(source)
                continue
            kept_sources.append(source)

        if removed_count == 0:
            return 0

        store = self._extensions_sources_file()
        if kept_sources:
            store.parent.mkdir(parents=True, exist_ok=True)
            store.write_text("\n".join(kept_sources) + "\n", encoding="utf-8")
        elif store.exists():
            store.unlink()
        return removed_count

    def _has_source_for_extension(self, extension_name: str) -> bool:
        sources = self._recorded_extension_sources()
        for source in sources:
            if extension_name in self._source_extension_names(source):
                return True
        return False

    def _source_extension_names(self, source: str) -> set[str]:
        try:
            registry = self._core_bridge.build_extension_registry([source])
            return set(registry.names)
        except Exception as exc:  # noqa: BLE001 - invalid source should not block removal
            self._log_exception(
                logger_name="brave.tui.extensions",
                message=f"source registry lookup failed for '{source}'",
                exc=exc,
            )
            source_path = self._source_to_local_path(source)
            if source_path is None or not source_path.exists():
                return set()
            try:
                manifests = discover_extensions([source_path])
            except FileNotFoundError:
                return set()
            return {manifest.name for manifest in manifests if getattr(manifest, "name", "")}

    def _install_source_to_managed_home(self, source: str) -> str:
        installer = ExtensionSourceInstaller(self._managed_extensions_root())
        return installer.install(source)

    def _managed_extensions_root(self) -> Path:
        return self._brave_home_root() / "extensions"

    def _remove_sources_for_extensions(self, sources: list[str], names: set[str]) -> list[str]:
        if not names:
            return sources
        kept: list[str] = []
        for source in sources:
            discovered = self._source_extension_names(source)
            if discovered.intersection(names):
                self._remove_managed_source_path(source)
                continue
            kept.append(source)
        return kept

    def _remove_managed_source_path(self, source: str) -> None:
        if not source.startswith("local:"):
            return
        raw = source.split(":", 1)[1].strip()
        if not raw:
            return
        source_path = Path(raw).expanduser().resolve()
        managed_root = self._managed_extensions_root().resolve()
        try:
            source_path.relative_to(managed_root)
        except ValueError:
            return
        if source_path.is_dir():
            shutil.rmtree(source_path, ignore_errors=True)
        elif source_path.exists():
            source_path.unlink(missing_ok=True)

    def _remove_extension_from_registry(self, extension_name: str) -> bool:
        removed = self._remove_extension_manifest(extension_name)
        stopped = self._stop_hot_loaded_extension(extension_name)
        removed_commands = self._unregister_extension_commands(extension_name)

        self._hot_loaded_extensions.pop(extension_name, None)
        self.clear_extension_state(extension_name)
        self.clear_status_contribution(extension_name)
        self._capability_handlers = {
            key: value
            for key, value in self._capability_handlers.items()
            if value[0] != extension_name
        }
        return removed or stopped or removed_commands > 0

    def _unregister_extension_commands(self, extension_name: str) -> int:
        tracked = self._extension_commands.pop(extension_name, set())
        if tracked:
            return self.commands.unregister_many(tracked)

        # Fallback for older runtimes where command tracking wasn't recorded.
        prefixes = {
            f"/{extension_name}:",
            f"/{extension_name}",
            f"/{extension_name.replace('-', '_')}:",
            f"/{extension_name.replace('-', '_')}",
        }
        candidates = [
            name
            for name in self.commands.all()
            if any(name.startswith(prefix) for prefix in prefixes)
        ]
        return self.commands.unregister_many(candidates)

    def _remove_extension_manifest(self, extension_name: str) -> bool:
        registry = self._extension_registry()
        if registry is None:
            return False
        remove = getattr(registry, "remove", None)
        if callable(remove):
            return bool(remove(extension_name))
        return False

    def _stop_hot_loaded_extension(self, extension_name: str) -> bool:
        extension = self._hot_loaded_extensions.get(extension_name)
        if extension is None:
            return False
        on_stop = getattr(extension, "on_stop", None)
        if callable(on_stop):
            try:
                on_stop()
            except Exception as exc:  # noqa: BLE001 - runtime boundary
                self._log_exception(
                    logger_name="brave.tui.extensions",
                    message=f"extension stop failed for '{extension_name}'",
                    exc=exc,
                )
                return False
        return True

    def _purge_extension_overrides(self, extension_name: str) -> bool:
        existing = self._read_extension_overrides(extension_name)
        if not existing:
            return False
        self._write_extension_overrides(extension_name, {})
        return True

    def _disabled_extensions(self) -> set[str]:
        path = self._extensions_disabled_file()
        if not path.is_file():
            return set()
        return {
            line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
        }

    def _set_extension_disabled(self, extension_name: str, disabled: bool) -> bool:
        names = self._disabled_extensions()
        before = set(names)
        if disabled:
            names.add(extension_name)
        else:
            names.discard(extension_name)
        if names == before:
            return False

        path = self._extensions_disabled_file()
        if names:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")
        elif path.exists():
            path.unlink()
        return True

    def _extensions_disabled_file(self) -> Path:
        return self._brave_home_root() / "extension.disabled"

    def _startup_message(self) -> str:
        reminder = self._startup_reminder_message()
        reload_notice = self._startup_reload_notice.strip()
        if reminder and reload_notice:
            return f"{reminder}; {reload_notice}"
        if reload_notice:
            return reload_notice
        return reminder

    def _startup_reminder_message(self) -> str:
        reminder = self.reminders.evaluate(
            self.persistence.list_resumable(),
            now=self._now(),
        )
        if not reminder:
            return ""

        count = int(reminder.get("count", 0))
        near_expiry_id = reminder.get("near_expiry_workflow_id")
        if near_expiry_id:
            return (
                f"resume reminder: {count} interrupted workflow(s); near expiry: {near_expiry_id}"
            )
        return f"resume reminder: {count} interrupted workflow(s)"

    def _sync_app_chrome(self) -> None:
        if self._active_app is None:
            return
        try:
            self._active_app.set_footer_contributions(self.status_contributions())
            set_icons = getattr(self._active_app, "set_footer_icons", None)
            if callable(set_icons):
                set_icons(self.status_icons())
            self._active_app.set_footer_runtime_center(self._runtime_center_text())
        except NoMatches:
            # Textual app may have already torn down chrome widgets during shutdown.
            return

    def _runtime_center_text(self) -> str:
        tokens: list[str] = []
        unread = self.notifications.unread_count()
        resumable = len(self.persistence.list_resumable())
        if self._active_app is not None and bool(getattr(self._active_app, "locked_mode", False)):
            tokens.append("workflow:locked")
        if resumable > 0:
            tokens.append(f"resumable:{resumable}")
        if unread > 0:
            tokens.append(f"unread:{unread}")
        return " ".join(tokens)

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _help_dir(self) -> Path:
        return Path(__file__).resolve().parent.parent.parent / "resources" / "help"

    def _load_help_markdown(self, file_name: str) -> str:
        path = self._help_dir() / file_name
        try:
            return path.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return f"# Missing manual\n\nNo help page found at `{path}`."

    def _extension_registry(self):
        if self._services is None or "engine.registry" not in self._services:
            return None
        try:
            return self._services.get("engine.registry")
        except KeyError:
            return None

    def _manifest_by_name(self, extension_name: str):
        if self._is_general_extension_name(extension_name):
            return None
        registry = self._extension_registry()
        if registry is None:
            return None
        if not registry.has(extension_name):
            return None
        return registry.get(extension_name)

    def _installed_extensions(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = [self._general_extension_entry()]
        registry = self._extension_registry()
        if registry is None:
            return items

        for name in registry.names:
            manifest = registry.get(name)
            items.append(
                {
                    "name": manifest.name,
                    "version": manifest.version,
                    "description": str(getattr(manifest, "description", "")).strip(),
                    "entry_point": manifest.entry_point,
                }
            )
        return items

    def _general_extension_entry(self) -> dict[str, str]:
        return {
            "name": self._GENERAL_EXTENSION_NAME,
            "version": self._GENERAL_EXTENSION_VERSION,
            "description": self._GENERAL_EXTENSION_DESCRIPTION,
            "entry_point": self._GENERAL_EXTENSION_ENTRY_POINT,
        }

    def extension_style_contract(self) -> dict[str, object]:
        """Return the enforced extension CSS contract for SDK consumers."""
        return {
            "scope": self._EXTENSION_STYLE_SCOPE,
            "required_prefix_rule": "<extension-name>-",
            "restricted_tokens": sorted(self._RESTRICTED_STYLE_TOKENS),
            "resource_glob": "src/**/*.tcss",
        }

    def validate_extension_stylesheet(self, extension_name: str, css_text: str) -> list[str]:
        """Validate extension CSS against prefix and scope guard rules."""
        return self._validate_extension_style_sheet(extension_name, css_text)

    def _installed_manifests(self) -> list[object]:
        registry = self._extension_registry()
        if registry is None:
            return []
        return [registry.get(name) for name in registry.names]

    def _apply_extension_styles(self, app: object) -> None:  # noqa: C901
        stylesheet = getattr(app, "stylesheet", None)
        if stylesheet is None:
            return
        loaded_count = 0
        rejected_count = 0

        for manifest in self._installed_manifests():
            extension_name = str(getattr(manifest, "name", "")).strip()
            if not extension_name:
                continue
            if self._is_shell_owned_stylesheet_extension(extension_name):
                continue
            css_paths = self._extension_css_paths(manifest)
            for css_path in css_paths:
                css_text = css_path.read_text(encoding="utf-8")
                violations = self._validate_extension_style_sheet(extension_name, css_text)
                if violations:
                    rejected_count += 1
                    reason = violations[0]
                    self.logs.append_runtime_entry(
                        logger="brave.tui.styles",
                        level="WARNING",
                        message=(
                            f"extension stylesheet rejected: {extension_name} "
                            f"({css_path.name}) - {reason}"
                        ),
                    )
                    self.push_notification(
                        severity="warning",
                        source="tui.styles",
                        text=(
                            f"stylesheet rejected for {extension_name}: {css_path.name} ({reason})"
                        ),
                    )
                    continue

                has_source = getattr(stylesheet, "has_source", None)
                if callable(has_source) and has_source(str(css_path)):
                    continue
                add_source = getattr(stylesheet, "add_source", None)
                if not callable(add_source):
                    continue
                add_source(css_text, read_from=str(css_path), scope=self._EXTENSION_STYLE_SCOPE)
                loaded_count += 1

        refresh_css = getattr(app, "refresh_css", None)
        if callable(refresh_css) and (loaded_count or rejected_count):
            refresh_css()

        if loaded_count:
            self.logs.append_runtime_entry(
                logger="brave.tui.styles",
                level="INFO",
                message=f"loaded {loaded_count} extension stylesheet(s)",
            )

    def _is_shell_owned_stylesheet_extension(self, extension_name: str) -> bool:
        normalized = str(extension_name).strip().lower().replace("-", "_")
        return normalized in self._SHELL_OWNED_STYLE_EXTENSIONS

    def _extension_css_paths(self, manifest) -> list[Path]:  # noqa: ANN001
        config_path = self._resolve_extension_config_path(manifest)
        if config_path is None:
            return []
        extension_root = config_path.parent
        src_dir = extension_root / "src"
        resources_dir = extension_root / "resources"

        css_paths: set[Path] = set()
        if src_dir.is_dir():
            css_paths.update(path for path in src_dir.rglob("*.tcss") if path.is_file())
        if resources_dir.is_dir():
            css_paths.update(path for path in resources_dir.rglob("*.tcss") if path.is_file())
        return sorted(css_paths)

    def _validate_extension_style_sheet(self, extension_name: str, css_text: str) -> list[str]:
        normalized_name = str(extension_name).strip().lower().replace("_", "-")
        required_prefix = f"{normalized_name}-"
        stripped = re.sub(r"/\*.*?\*/", "", css_text or "", flags=re.DOTALL)
        violations: list[str] = []
        for match in self._STYLE_RULE_SELECTOR_RE.finditer(stripped):
            selector_group = str(match.group(1) or "").strip()
            if not selector_group:
                continue
            selectors = [item.strip() for item in selector_group.split(",") if item.strip()]
            for selector in selectors:
                tokens = [
                    token.group("token").strip().lower()
                    for token in self._STYLE_TOKEN_RE.finditer(selector)
                    if token.group("token")
                ]
                if not tokens:
                    violations.append("selectors must target extension-prefixed ids/classes")
                    continue
                for token in tokens:
                    if token in self._RESTRICTED_STYLE_TOKENS:
                        violations.append(
                            f"selector '{selector}' targets restricted shell token '{token}'"
                        )
                        continue
                    if not token.startswith(required_prefix):
                        violations.append(
                            f"selector '{selector}' must use '{required_prefix}' prefix"
                        )
        return violations

    def _extension_settings_markdown(self, manifest) -> str:  # noqa: ANN001 - manifest protocol
        defaults = self._read_extension_defaults(manifest)
        overrides = self._read_extension_overrides(manifest.name)

        descriptions = self._read_extension_setting_descriptions(
            manifest,
            defaults,
            overrides,
        )
        keys = sorted(
            (key for key in (set(defaults) | set(overrides)) if key != "..."),
            key=str.lower,
        )
        lines = [
            f"# Extension Settings: {manifest.name}",
            "",
            f"Version: `{manifest.version}`",
            f"Entry point: `{manifest.entry_point}`",
            "",
            "| Key | Type | Description | Default | Override | Effective |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        if not keys:
            lines.append("| (none) | - | - | - | - | - |")
        for key in keys:
            default = defaults.get(key)
            override = overrides.get(key)
            effective = override if key in overrides else default
            value_type = type(default).__name__ if default is not None else "unknown"
            description = self._render_setting_value(descriptions.get(key, "(missing description)"))
            lines.append(
                "| "
                f"`{key}` | {value_type} | {description} | "
                f"{self._render_setting_value(default)} | "
                f"{self._render_setting_value(override)} | "
                f"{self._render_setting_value(effective)} |"
            )

        lines.extend(
            [
                "",
                "Use `/extension:set <name> <key> <value>` to set one override.",
                "Use `/extension:reset <name> <key>` to clear one override.",
            ]
        )
        return "\n".join(lines)

    def _read_extension_defaults(self, manifest) -> dict[str, Any]:  # noqa: ANN001 - manifest protocol
        payload = self._read_extension_config_payload(manifest)
        if not payload:
            return {}
        payload.pop("settings_schema", None)
        flat = self._flatten_settings(payload)
        return {str(key): value for key, value in flat.items() if str(key).strip() != "..."}

    def _read_extension_config_payload(self, manifest) -> dict[str, Any]:  # noqa: ANN001
        config_path = self._resolve_extension_config_path(manifest)
        if config_path is None:
            return {}
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return {}
        return dict(payload)

    def _resolve_extension_config_path(self, manifest) -> Path | None:  # noqa: ANN001 - manifest protocol
        source = getattr(manifest, "source_path", None)
        if source is None:
            return None
        source_path = Path(source)
        start_dir = source_path.parent if source_path.is_file() else source_path
        for depth, directory in enumerate([start_dir, *start_dir.parents]):
            if depth > 4:
                break
            candidate = directory / "config.yaml"
            if candidate.is_file():
                return candidate
        return None

    def _read_extension_setting_descriptions(  # noqa: C901, PLR0912
        self,
        manifest,
        defaults: dict[str, Any],
        overrides: dict[str, Any],
    ) -> dict[str, str]:  # noqa: ANN001
        keys = sorted(
            (key for key in (set(defaults) | set(overrides)) if key != "..."),
            key=str.lower,
        )
        if not keys:
            return {}

        payload = self._read_extension_config_payload(manifest)
        schema = payload.get("settings_schema") if isinstance(payload, dict) else None
        if not isinstance(schema, dict):
            return {key: "(missing description)" for key in keys}

        descriptions = schema.get("descriptions")
        if not isinstance(descriptions, dict):
            return {key: "(missing description)" for key in keys}

        exact_map: dict[str, str] = {}
        exact = descriptions.get("exact")
        if isinstance(exact, dict):
            exact_map = {
                str(key): str(value)
                for key, value in exact.items()
                if str(key).strip() and str(value).strip()
            }

        regex_rules: list[tuple[re.Pattern[str], str]] = []
        regex = descriptions.get("regex")
        if isinstance(regex, dict):
            for pattern, text in regex.items():
                try:
                    regex_rules.append((re.compile(str(pattern)), str(text)))
                except re.error:
                    continue
        elif isinstance(regex, list):
            for item in regex:
                if not isinstance(item, dict):
                    continue
                pattern = str(item.get("pattern") or "").strip()
                text = str(item.get("description") or "").strip()
                if not pattern or not text:
                    continue
                try:
                    regex_rules.append((re.compile(pattern), text))
                except re.error:
                    continue

        resolved: dict[str, str] = {}
        for key in keys:
            if key in exact_map:
                resolved[key] = exact_map[key]
                continue
            description = ""
            for pattern, text in regex_rules:
                if pattern.fullmatch(key):
                    description = text
                    break
            resolved[key] = description or "(missing description)"
        return resolved

    def _read_extension_overrides(self, extension_name: str) -> dict[str, Any]:
        config_path = self._brave_home_root() / "config.yaml"
        if not config_path.is_file():
            return {}
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return {}

        section = payload.get("extensions")
        if not isinstance(section, dict):
            return {}
        ext_section = section.get(extension_name)
        if not isinstance(ext_section, dict):
            return {}
        flat = self._flatten_settings(ext_section)
        return {str(key): value for key, value in flat.items() if str(key).strip() != "..."}

    def _read_general_overrides(self) -> dict[str, Any]:
        payload = self._read_runtime_config_payload()
        flat = self._flatten_settings(payload)
        return {
            str(key): value for key, value in flat.items() if self._is_general_setting_key(str(key))
        }

    def _write_extension_overrides(self, extension_name: str, overrides: dict[str, Any]) -> None:
        payload = self._read_runtime_config_payload()

        section = payload.get("extensions")
        if not isinstance(section, dict):
            section = {}
            payload["extensions"] = section

        clean_overrides = {
            str(key): value for key, value in overrides.items() if str(key).strip() != "..."
        }
        nested_overrides = self._unflatten_settings(clean_overrides)
        if nested_overrides:
            section[extension_name] = nested_overrides
        else:
            section.pop(extension_name, None)

        if not section:
            payload.pop("extensions", None)

        self._write_runtime_config_payload(payload)

    def _write_general_overrides(self, overrides: dict[str, Any]) -> None:
        payload = self._read_runtime_config_payload()
        flat = self._flatten_settings(payload)
        retained = {
            key: value for key, value in flat.items() if not self._is_general_setting_key(str(key))
        }
        clean_overrides = {
            str(key): value
            for key, value in overrides.items()
            if str(key).strip() != "..." and self._is_general_setting_key(str(key))
        }
        retained.update(clean_overrides)
        self._write_runtime_config_payload(self._unflatten_settings(retained))

    def _read_runtime_config_payload(self) -> dict[str, Any]:
        config_path = self._brave_home_root() / "config.yaml"
        if not config_path.is_file():
            return {}
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            return {}
        return dict(loaded)

    def _write_runtime_config_payload(self, payload: dict[str, Any]) -> None:
        config_path = self._brave_home_root() / "config.yaml"
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")

    def _is_general_extension_name(self, extension_name: str) -> bool:
        return str(extension_name).strip().lower() == self._GENERAL_EXTENSION_NAME

    def _is_general_setting_key(self, key: str) -> bool:
        key_name = str(key).strip()
        return (
            key_name == "log.level"
            or key_name.startswith("general.")
            or key_name.startswith("security.master_key.")
        )

    def _general_bool_setting(self, key: str) -> bool:
        merged = self._general_setting_defaults()
        merged.update(self._read_general_overrides())
        value = merged.get(key)
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    def _general_interval_hours_setting(self) -> float:
        merged = self._general_setting_defaults()
        merged.update(self._read_general_overrides())
        raw = merged.get("general.update.check.interval_hours", 24)
        try:
            parsed = float(raw)
        except (TypeError, ValueError):
            return 24.0
        return max(1.0, parsed)

    def _general_repository_setting(self) -> str:
        merged = self._general_setting_defaults()
        merged.update(self._read_general_overrides())
        repository = str(
            merged.get(
                "general.update.repository",
                "lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem",
            )
        ).strip()
        if not repository:
            return "lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem"
        return repository

    def _general_setting_defaults(self) -> dict[str, object]:
        return dict(self._GENERAL_SETTING_DEFAULTS)

    def _general_setting_descriptions(
        self,
        defaults: dict[str, object],
        overrides: dict[str, object],
    ) -> dict[str, str]:
        keys = set(defaults) | set(overrides)
        return {
            key: self._GENERAL_SETTING_DESCRIPTIONS.get(key, "(custom framework setting)")
            for key in keys
        }

    def _general_settings_markdown(self) -> str:
        defaults = self._general_setting_defaults()
        overrides = self._read_general_overrides()
        descriptions = self._general_setting_descriptions(defaults, overrides)
        keys = sorted((set(defaults) | set(overrides)), key=str.lower)
        lines = [
            "# Extension Settings: general",
            "",
            f"Version: `{self._GENERAL_EXTENSION_VERSION}`",
            f"Entry point: `{self._GENERAL_EXTENSION_ENTRY_POINT}`",
            "",
            "| Key | Type | Description | Default | Override | Effective |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        if not keys:
            lines.append("| (none) | - | - | - | - | - |")
        for key in keys:
            default = defaults.get(key)
            override = overrides.get(key)
            effective = override if key in overrides else default
            value_type = type(default).__name__ if default is not None else "unknown"
            description = self._render_setting_value(descriptions.get(key, "(missing description)"))
            lines.append(
                "| "
                f"`{key}` | {value_type} | {description} | "
                f"{self._render_setting_value(default)} | "
                f"{self._render_setting_value(override)} | "
                f"{self._render_setting_value(effective)} |"
            )
        lines.extend(
            [
                "",
                "Use `/extension:set general <key> <value>` to set one framework override.",
                "Use `/extension:reset general <key>` to clear one framework override.",
            ]
        )
        return "\n".join(lines)

    def _flatten_settings(
        self,
        payload: dict[str, Any],
        prefix: str = "",
    ) -> dict[str, Any]:
        flattened: dict[str, Any] = {}
        for raw_key, value in payload.items():
            key = str(raw_key).strip()
            if not key or key == "...":
                continue
            dotted = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict) and value:
                nested = self._flatten_settings(value, dotted)
                for nested_key, nested_value in nested.items():
                    flattened[nested_key] = nested_value
                continue
            flattened[dotted] = value
        return flattened

    def _unflatten_settings(self, payload: dict[str, Any]) -> dict[str, Any]:
        nested: dict[str, Any] = {}
        for raw_key, value in payload.items():
            key = str(raw_key).strip()
            if not key or key == "...":
                continue
            cursor: dict[str, Any] = nested
            parts = [part for part in key.split(".") if part.strip()]
            if not parts:
                continue
            for part in parts[:-1]:
                existing = cursor.get(part)
                if not isinstance(existing, dict):
                    existing = {}
                    cursor[part] = existing
                cursor = existing
            cursor[parts[-1]] = value
        return nested

    def _validate_extension_setting_type(
        self,
        defaults: dict[str, Any],
        key: str,
        value: object,
    ) -> None:
        if key not in defaults:
            return
        default_value = defaults[key]
        if default_value is None:
            return
        if not isinstance(value, type(default_value)):
            expected = type(default_value).__name__
            got = type(value).__name__
            raise TypeError(f"expected {expected}, got {got}")

    def _render_setting_value(self, value: Any) -> str:
        if value is None:
            return "-"
        if isinstance(value, str):
            return value.replace("|", "\\|")
        rendered = yaml.safe_dump(value, default_flow_style=True).strip()
        return rendered.replace("...", "-").replace("|", "\\|")

    def _recorded_extension_sources(self) -> list[str]:
        store = self._extensions_sources_file()
        if not store.is_file():
            return []
        return [
            line.strip() for line in store.read_text(encoding="utf-8").splitlines() if line.strip()
        ]

    def _extensions_sources_file(self) -> Path:
        return self._brave_home_root() / "extensions.sources"

    def _brave_home_root(self) -> Path:
        return self.home_root.parent
