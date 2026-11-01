"""Tests for TUI extension lifecycle and runtime wiring."""

import asyncio
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
import zipfile

import yaml

from textual.css.query import NoMatches

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.extensions import ExtensionManifest, ExtensionRegistry
from brave.core.secrets import SessionSecretStore
from brave.engine.services import ServiceRegistry
from tui_state.persistence_schema import PersistenceSchema
from tui_ext import TuiExtension
import tui_runtime_pkg.tui_runtime as tui_runtime_module
import pytest
from tui_runtime_pkg.extension_source_installer import ExtensionSourceInstaller
import tui_runtime_pkg.extension_source_installer as extension_installer_module
from tui_runtime_pkg.tui_runtime import TuiRuntime
from tui_workflows.workflow import STATE_INTERRUPTED, Workflow


class _FakeApp:
    def __init__(self) -> None:
        self.resume_screen = None


class _CancelApp:
    def __init__(self) -> None:
        self.locked_mode = True
        self.workspace_cleared = False

    def clear_workspace(self) -> None:
        self.workspace_cleared = True

    def set_locked_mode(self, locked_mode: bool) -> None:
        self.locked_mode = bool(locked_mode)


class _LogsPageApp:
    def __init__(self) -> None:
        self.entries: list[dict[str, str]] = []
        self.detail_loader = None

    def open_logs_page(self, entries: list[dict[str, str]], detail_loader=None) -> None:
        self.entries = entries
        self.detail_loader = detail_loader


class _StaleChromeApp:
    locked_mode = False

    def set_footer_contributions(self, _contributions) -> None:  # noqa: ANN001
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")

    def set_footer_icons(self, _icons) -> None:  # noqa: ANN001
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")

    def set_footer_runtime_center(self, _text: str) -> None:
        raise NoMatches("No nodes match '#footer' on Screen(id='_default')")


class _RunExitApp:
    def __init__(self) -> None:
        self.run_called = False

    def run(self) -> None:
        self.run_called = True


class _RunReloadApp:
    def __init__(self, runtime: TuiRuntime) -> None:
        self._runtime = runtime
        self.run_called = False

    def run(self) -> None:
        self.run_called = True
        self._runtime._restart_requested = True  # noqa: SLF001 - runtime lifecycle test


class _Context:
    def __init__(self, services) -> None:  # noqa: ANN001 - test helper
        self.services = services


class _PopupApp:
    def __init__(self) -> None:
        self.popup_title = ""
        self.popup_markdown = ""

    def show_markdown_popup(self, title: str, markdown: str) -> None:
        self.popup_title = title
        self.popup_markdown = markdown


class _ExtensionsPageApp:
    def __init__(self) -> None:
        self.entries: list[dict[str, str]] | None = None
        self.sources: list[str] | None = None

    def open_extensions_page(self, entries: list[dict[str, str]], sources: list[str]) -> None:
        self.entries = entries
        self.sources = sources


class _ReloadApp:
    def __init__(self) -> None:
        self.footer_messages: list[str] = []
        self.runtime_centers: list[str] = []
        self.locked_mode = False
        self.exit_called = False

    def set_footer_message(self, message: str) -> None:
        self.footer_messages.append(message)

    def set_footer_runtime_center(self, text: str) -> None:
        self.runtime_centers.append(text)

    def set_footer_contributions(self, _contributions) -> None:  # noqa: ANN001
        return

    def set_footer_icons(self, _icons) -> None:  # noqa: ANN001
        return

    def exit(self) -> None:
        self.exit_called = True


class _Registry:
    def __init__(self, manifests: dict[str, ExtensionManifest]) -> None:
        self._manifests = manifests
        self.remove_calls: list[str] = []

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._manifests.keys())

    def has(self, name: str) -> bool:
        return name in self._manifests

    def get(self, name: str) -> ExtensionManifest:
        return self._manifests[name]

    def remove(self, name: str) -> bool:
        self.remove_calls.append(name)
        if name in self._manifests:
            self._manifests.pop(name)
            return True
        return False


def _write_test_extension(folder: Path, name: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    source_dir = folder / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    (folder / "extension.yaml").write_text(
        "\n".join(
            [
                f"name: {name}",
                "description: test extension",
                "version: 1.0.0",
                f"entry_point: {name}_ext:{name.title()}Extension",
                "dependencies: []",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (source_dir / f"{name}_ext.py").write_text(
        "class Placeholder:\n    pass\n",
        encoding="utf-8",
    )


@pytest.fixture(autouse=True)
def _disable_external_update_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        tui_runtime_module.ReleaseUpdateNotifier,
        "check",
        lambda _self, current_cli_version=None, extension_versions=None: [],
    )


def test_provide_services_exposes_sdk_and_runtime_is_lazy():
    ext = TuiExtension()
    ext.on_initialize({"interactive": False, "home_root": "~/.brave/tui-test"})
    services = ext.provide_services(context=None)
    assert "tui.sdk" in services
    state = services["tui.sdk"].breadcrumbs.create("Help", "Root")
    assert state.segments == ("Help", "Root")
    assert ext.run(context=None) == []


def test_runtime_resolves_home_root_and_registers_builtins():
    runtime = TuiRuntime({"home_root": "~/.brave/tui-unit"})
    assert runtime.home_root == Path("~/.brave/tui-unit").expanduser()
    commands = set(runtime.commands.all())
    assert {
        "/status",
        "/tui:status",
        "/logs",
        "/tui:logs",
        "/workflow:cancel",
        "/help",
        "/tui:help",
        "/quit",
        "/tui:quit",
        "/login",
    }.issubset(commands)
    assert "/log" not in commands
    assert {
        "/retry",
        "/workflow:resume",
        "/workflow:resume:list",
        "/workflow:discard",
        "/notifications",
        "/tui:notifications",
        "/extensions:list",
        "/extension:settings",
        "/extension:disable",
        "/extension:enable",
        "/extension:remove",
        "/reload",
        "/extension:install",
        "/updates:install",
    }.issubset(commands)


def test_runtime_builtin_settings_commands_register_help_pages(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    commands = set(runtime.commands.all())
    assert {
        "/extension:set",
        "/extension:reset",
    }.issubset(commands)

    assert "# /extension:set" in runtime.commands.man_page("/extension:set")
    assert "# /extension:reset" in runtime.commands.man_page("/extension:reset")
    assert "/updates:install" in commands
    assert "# /updates:install" in runtime.commands.man_page("/updates:install")


def test_runtime_create_app_does_not_require_screen_stack(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    app = runtime.create_app()

    assert app.startup_message == ""
    assert "# BRAVE: Business Resilient Abstracted Value Ecosystem" in app.help_markdown


def test_runtime_create_app_includes_startup_reload_failure_notice(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())

    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload failed: 1 extension(s) could not be loaded",
    )

    runtime.bind_services(services)
    app = runtime.create_app()

    assert "reload failed:" in app.startup_message


def test_runtime_registers_markdown_manuals(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    assert "# /status" in runtime.commands.man_page("/status")


def test_runtime_run_clears_active_app_after_exit(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    fake = _RunExitApp()

    def _create_app():
        runtime._active_app = fake  # noqa: SLF001 - lifecycle test
        return fake

    monkeypatch.setattr(runtime, "create_app", _create_app)

    runtime.run()

    assert fake.run_called is True
    assert runtime._active_app is None  # noqa: SLF001 - lifecycle test


def test_runtime_run_restarts_when_requested(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    first = _RunReloadApp(runtime)
    second = _RunExitApp()
    apps = [first, second]

    def _create_app():
        app = apps.pop(0)
        runtime._active_app = app  # noqa: SLF001 - lifecycle test
        return app

    monkeypatch.setattr(runtime, "create_app", _create_app)

    runtime.run()

    assert first.run_called is True
    assert second.run_called is True
    assert runtime._active_app is None  # noqa: SLF001 - lifecycle test


def test_runtime_sync_chrome_ignores_missing_footer(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    runtime._active_app = _StaleChromeApp()  # noqa: SLF001 - lifecycle test

    runtime.set_status_contribution("test", "left", "contracts:ready")
    runtime.clear_status_contribution("test", "left")
    status_entries = runtime.logs.list_items()

    assert any(
        "[status:set] extension=test slot=left text=contracts:ready"
        in str(entry.get("message", ""))
        for entry in status_entries
    )
    assert any(
        "[status:clear] extension=test slot=left text=contracts:ready"
        in str(entry.get("message", ""))
        for entry in status_entries
    )


def test_runtime_status_icon_requires_tooltip(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    with pytest.raises(ValueError, match="tooltip is required"):
        runtime.set_status_icon(
            extension_id="test",
            icon_id="context",
            icon="🧠",
            value="32k",
            tooltip="",
            active=True,
        )


def test_runtime_resume_and_discard_flow(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    workflow = Workflow(
        workflow_id="wf-1",
        workflow_type="product.create",
        command="/product create",
        status=STATE_INTERRUPTED,
    )
    schema = PersistenceSchema()
    record = schema.from_workflow(
        workflow,
        now=datetime(2099, 1, 5, 12, 0, tzinfo=timezone.utc),
        retention_days=7,
    )
    runtime.persistence.save_interrupted(record)

    app = _FakeApp()
    resume_message = runtime.commands.execute("/workflow:resume:list", app, [])
    assert "resume screen open" in str(resume_message)

    confirm_message = runtime.commands.execute("/workflow:discard", app, ["wf-1"])
    assert "confirm discard" in str(confirm_message)

    done_message = runtime.commands.execute("/workflow:discard", app, ["wf-1", "confirm"])
    assert done_message == "discarded workflow wf-1"
    assert runtime.persistence.list_resumable(now=datetime(2099, 1, 6, tzinfo=timezone.utc)) == []


def test_workflow_cancel_clears_workspace_and_unlocks_mode(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    app = _CancelApp()
    message = runtime.commands.execute("/workflow:cancel", app, [])

    assert message == "cancel acknowledged"
    assert app.workspace_cleared is True
    assert app.locked_mode is False
    assert runtime.surfaces.mounted_ids() == set()


def test_logs_and_log_commands_route_to_runtime_trace_surface(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    app = _LogsPageApp()

    logging.getLogger("brave.tests.logs").warning("runtime log not auto-captured")
    runtime.logs.append_runtime_entry(
        logger="brave.tui.status",
        level="INFO",
        message="runtime activity visible",
    )
    logs_message = runtime.commands.execute("/logs", app, [])

    assert logs_message.startswith("logs: ")
    assert len(app.entries) >= 1
    assert any("runtime activity visible" in str(entry.get("message", "")) for entry in app.entries)
    assert callable(app.detail_loader)
    assert not runtime.commands.exists("/log")


def test_general_file_log_path_prefers_general_namespace_key(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    configured = tmp_path / "configured.log"
    runtime._general_config = {"general.log.file.path": str(configured)}  # noqa: SLF001

    resolved = runtime._general_file_log_path()  # noqa: SLF001 - config wiring coverage

    assert resolved == configured


def test_read_general_file_log_entries_reads_configured_file_path(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    log_path = tmp_path / "runtime.log"
    log_path.write_text(
        "\n".join(
            (
                "2026-10-28 18:51:27,902 INFO     brave.tui.footer: "
                "footer status: logs: 12 item(s)",
                "2026-10-28 18:51:28,039 WARNING  brave.tui.styles: stylesheet rejected",
            )
        ),
        encoding="utf-8",
    )
    runtime._general_config = {"general.log.file.path": str(log_path)}  # noqa: SLF001

    entries = runtime._read_general_file_log_entries()  # noqa: SLF001

    assert len(entries) == 2
    assert entries[0]["logger"] == "brave.tui.footer"
    assert entries[1]["level"] == "WARNING"


def test_runtime_unlock_master_key_unlocks_secrets_service(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    services = ServiceRegistry()
    services.add(
        "secrets.store",
        SessionSecretStore(
            path=tmp_path / "secrets.enc",
            master_key=b"secret",
            allow_managed_key=False,
        ),
    )
    runtime.bind_services(services)

    message = runtime.unlock_master_key("secret")

    assert message == "master key accepted"


def test_runtime_login_with_provider_uses_auth_service(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object | None]] = []
            self._providers = {"copilot": {"flow": "device_code"}}

        def get_access_token(self, provider: str, app=None) -> str:  # noqa: ANN001
            self.calls.append((provider, app))
            return "token"

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = _AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == [("copilot", app)]


def test_runtime_login_with_provider_runs_async_when_app_supports_call_from_thread(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object | None]] = []
            self._providers = {"copilot": {"flow": "device_code"}}
            self.done = threading.Event()

        def get_access_token(self, provider: str, app=None) -> str:  # noqa: ANN001
            self.calls.append((provider, app))
            self.done.set()
            return "token"

    class _AppStub:
        def __init__(self) -> None:
            self.messages: list[str] = []

        def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
            return callback(*args, **kwargs)

        def set_footer_message(self, text: str) -> None:
            self.messages.append(str(text))

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = _AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = _AppStub()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login started: copilot"
    assert auth_stub.done.wait(1.0)
    assert auth_stub.calls == [("copilot", app)]
    assert app.messages and "login started for provider 'copilot'" in app.messages[0]


def test_runtime_login_with_provider_returns_cancelled_message(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self._providers = {"copilot": {"flow": "authorization_header"}}

        def get_access_token(self, provider: str, app=None) -> str:  # noqa: ANN001
            del app
            raise ValueError(f"auth configuration cancelled for provider '{provider}'")

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add("auth", _AuthClientStub())
    runtime.bind_services(services)

    message = runtime.commands.execute("/login", object(), ["copilot"])

    assert message == "login cancelled for provider 'copilot'"


def test_runtime_login_provider_lookup_is_case_insensitive(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object | None]] = []
            self._providers = {"copilot": {"flow": "device_code"}}

        def get_access_token(self, provider: str, app=None) -> str:  # noqa: ANN001
            self.calls.append((provider, app))
            return "token"

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = _AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["Copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == [("copilot", app)]


def test_runtime_login_provider_lookup_supports_list_providers(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object | None]] = []

        def list_providers(self) -> list[str]:
            return ["copilot"]

        def get_access_token(self, provider: str, app=None) -> str:  # noqa: ANN001
            self.calls.append((provider, app))
            return "token"

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = _AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == [("copilot", app)]


def test_runtime_command_argument_suggestions_for_login_provider_prefix(tmp_path):
    class _AuthClientStub:
        def __init__(self) -> None:
            self._providers = {
                "copilot": {"flow": "device_code"},
                "marketplace": {"flow": "device_code"},
            }

    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add("auth", _AuthClientStub())
    runtime.bind_services(services)

    suggestions = runtime.command_argument_suggestions("/login", "co")

    assert suggestions == [("/login copilot", "Auth provider")]


def test_runtime_command_argument_suggestions_ignore_non_login_commands(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    suggestions = runtime.command_argument_suggestions("/status", "")

    assert suggestions == []


def test_runtime_startup_reminder_message_uses_scheduler_contract(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    workflow = Workflow(
        workflow_id="wf-urgent",
        workflow_type="product.create",
        command="/product create",
        status=STATE_INTERRUPTED,
    )
    schema = PersistenceSchema()
    record = schema.from_workflow(
        workflow,
        now=datetime(2099, 1, 5, 12, 0, tzinfo=timezone.utc),
        retention_days=1,
    )
    runtime.persistence.save_interrupted(record)
    runtime._now = lambda: datetime(2099, 1, 6, tzinfo=timezone.utc)  # type: ignore[method-assign]

    reminder_message = runtime._startup_reminder_message()

    assert "resume reminder:" in reminder_message
    assert "1 interrupted workflow(s)" in reminder_message


def test_non_tty_mode_is_skipped_by_default(monkeypatch):
    ext = TuiExtension()
    ext.on_initialize({"interactive": True, "interactive_non_tty": False})
    monkeypatch.setattr("sys.stdout.isatty", lambda: False)
    assert ext.run(context=None) == []


def test_extensions_list_routes_to_page_and_includes_description(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    services = ServiceRegistry()
    services.add("engine.registry", _Registry({"auth": manifest}))
    runtime.bind_services(services)

    app = _ExtensionsPageApp()
    message = runtime.commands.execute("/extensions:list", app, [])

    assert message == "extensions: 2 loaded, 0 source(s)"
    assert app.entries is not None
    assert app.entries[0]["name"] == "general"
    assert app.entries[1]["name"] == "auth"
    assert app.entries[1]["description"] == "Auth token provider"


def test_extensions_list_uses_recorded_sources_without_registry(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    sources_file = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    sources_file.parent.mkdir(parents=True, exist_ok=True)
    sources_file.write_text("local:/tmp/ext-a\nlocal:/tmp/ext-b\n", encoding="utf-8")

    app = _ExtensionsPageApp()
    message = runtime.commands.execute("/extensions:list", app, [])

    assert message == "extensions: 1 loaded, 2 source(s)"
    assert app.entries is not None
    assert app.entries[0]["name"] == "general"
    assert app.sources == ["local:/tmp/ext-a", "local:/tmp/ext-b"]


def test_general_settings_can_be_set_and_reset_via_extension_commands(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    saved = runtime.commands.execute(
        "/extension:set",
        app=None,
        args=["general", "general.log.file.enabled", "true"],
    )
    assert "saved setting general.general.log.file.enabled" in saved

    config_file = runtime._brave_home_root() / "config.yaml"  # noqa: SLF001 - test assertion
    content = config_file.read_text(encoding="utf-8")
    assert "general:" in content
    assert "enabled: true" in content

    reset = runtime.commands.execute(
        "/extension:reset",
        app=None,
        args=["general", "general.log.file.enabled"],
    )
    assert "reset setting general.general.log.file.enabled" in reset

    refreshed = config_file.read_text(encoding="utf-8")
    assert "enabled: true" not in refreshed


def test_extension_settings_general_opens_framework_settings_popup(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _PopupApp()

    message = runtime.commands.execute("/extension:settings", app, ["general"])

    assert message == "settings opened: general"
    assert app.popup_title == "Settings: general"
    assert "general.log.file.enabled" in app.popup_markdown
    assert "general.master_login.timeout_minutes" in app.popup_markdown
    assert "general.master_login.warn_before_minutes" in app.popup_markdown
    assert "general.update.repository" in app.popup_markdown
    assert "general.update.check.enabled" in app.popup_markdown
    assert "general.update.check.interval_hours" in app.popup_markdown
    assert "security.master_key.mode" in app.popup_markdown


def test_read_extension_setting_descriptions_supports_exact_and_regex(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source_dir = tmp_path / "extensions" / "auth"
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "config.yaml").write_text(
        "providers:\n"
        "  marketplace:\n"
        "    flow: device_code\n"
        "    client_id: abc\n"
        "token_url: https://example/token\n"
        "settings_schema:\n"
        "  descriptions:\n"
        "    exact:\n"
        "      token_url: Token endpoint URL\n"
        "    regex:\n"
        "      '^providers[.][^.]+[.]flow$': Auth flow for provider\n"
        "      '^providers[.][^.]+[.]client_id$': OAuth client ID for provider\n",
        encoding="utf-8",
    )

    class _Manifest:
        name = "auth"
        source_path = str(source_dir / "extension.yaml")

    defaults = runtime._read_extension_defaults(_Manifest())  # noqa: SLF001 - testing helper behavior
    descriptions = runtime._read_extension_setting_descriptions(  # noqa: SLF001 - testing helper behavior
        _Manifest(),
        defaults,
        {},
    )

    assert descriptions["token_url"] == "Token endpoint URL"
    assert descriptions["providers.marketplace.flow"] == "Auth flow for provider"
    assert descriptions["providers.marketplace.client_id"] == "OAuth client ID for provider"


def test_read_extension_defaults_flattens_nested_settings(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source_dir = tmp_path / "extensions" / "auth"
    source_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "config.yaml").write_text(
        "providers:\n"
        "  marketplace:\n"
        "    flow: device_code\n"
        "    client_id: abc\n"
        "token_url: https://example/token\n",
        encoding="utf-8",
    )

    class _Manifest:
        name = "auth"
        source_path = str(source_dir / "extension.yaml")

    defaults = runtime._read_extension_defaults(_Manifest())  # noqa: SLF001 - testing helper behavior

    assert defaults["providers.marketplace.flow"] == "device_code"
    assert defaults["providers.marketplace.client_id"] == "abc"
    assert defaults["token_url"] == "https://example/token"
    assert "providers" not in defaults


def test_read_extension_defaults_resolves_config_from_src_ancestor(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    extension_root = tmp_path / "extensions" / "lcap"
    manifest_dir = extension_root / "src" / "lcap_control_ext"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (extension_root / "config.yaml").write_text(
        "auth_provider: marketplace\n"
        "api_base_url: https://registration.example\n"
        "settings_schema:\n"
        "  descriptions:\n"
        "    exact:\n"
        "      auth_provider: Auth provider used for registration and governance calls.\n",
        encoding="utf-8",
    )

    class _Manifest:
        name = "lcap-control"
        source_path = str(manifest_dir / "extension.yaml")

    defaults = runtime._read_extension_defaults(_Manifest())  # noqa: SLF001 - testing helper behavior
    descriptions = runtime._read_extension_setting_descriptions(  # noqa: SLF001 - testing helper behavior
        _Manifest(),
        defaults,
        {},
    )

    assert defaults["auth_provider"] == "marketplace"
    assert defaults["api_base_url"] == "https://registration.example"
    assert (
        descriptions["auth_provider"] == "Auth provider used for registration and governance calls."
    )


def test_extension_stylesheet_validation_enforces_prefix_and_shell_boundaries(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    valid_css = """
    #odcs-contracts-panel { color: red; }
    .odcs-contracts-table { border: round #6fc7ff; }
    """
    invalid_css = """
    #header { color: red; }
    #panel { color: blue; }
    """

    assert runtime._validate_extension_style_sheet("odcs-contracts", valid_css) == []  # noqa: SLF001
    violations = runtime._validate_extension_style_sheet("odcs-contracts", invalid_css)  # noqa: SLF001
    assert any("restricted shell token" in item for item in violations)
    assert any("must use 'odcs-contracts-' prefix" in item for item in violations)


def test_auth_stylesheets_satisfy_extension_selector_contract(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    repo_root = Path(__file__).resolve().parents[3]
    css_paths = (
        repo_root / "extensions/auth/src/auth_screen/auth_mode_forms.tcss",
        repo_root / "extensions/auth/src/auth_screen/auth.tcss",
    )

    for css_path in css_paths:
        css_text = css_path.read_text(encoding="utf-8")
        assert runtime._validate_extension_style_sheet("auth", css_text) == []  # noqa: SLF001


def test_create_app_loads_extension_stylesheets_from_resources(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    extension_root = tmp_path / "extensions" / "odcs"
    extension_root.mkdir(parents=True, exist_ok=True)
    (extension_root / "config.yaml").write_text("key: value\n", encoding="utf-8")
    resources = extension_root / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    css_path = resources / "odcs.tcss"
    css_path.write_text("#odcs-contracts-panel { color: red; }\n", encoding="utf-8")
    manifest = ExtensionManifest(
        name="odcs-contracts",
        version="1.0.0",
        entry_point="odcs_ext:OdcsContractsExtension",
        source_path=extension_root / "extension.yaml",
    )
    registry = ExtensionRegistry()
    registry.register(manifest)
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    app = runtime.create_app()

    assert str(css_path) in app.stylesheet.source
    assert any(
        "loaded 1 extension stylesheet(s)" in str(entry.get("message", ""))
        for entry in runtime.logs.list_items()
    )


def test_create_app_rejects_non_namespaced_extension_stylesheets(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    extension_root = tmp_path / "extensions" / "odcs"
    extension_root.mkdir(parents=True, exist_ok=True)
    (extension_root / "config.yaml").write_text("key: value\n", encoding="utf-8")
    resources = extension_root / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    (resources / "odcs.tcss").write_text("#header { color: red; }\n", encoding="utf-8")
    manifest = ExtensionManifest(
        name="odcs-contracts",
        version="1.0.0",
        entry_point="odcs_ext:OdcsContractsExtension",
        source_path=extension_root / "extension.yaml",
    )
    registry = ExtensionRegistry()
    registry.register(manifest)
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    app = runtime.create_app()

    assert str(resources / "odcs.tcss") not in app.stylesheet.source
    assert any(
        "stylesheet rejected for odcs-contracts" in str(item.get("text", ""))
        for item in runtime.notifications.list_items()
    )


def test_create_app_skips_shell_owned_extension_stylesheet_validation(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    extension_root = tmp_path / "extensions" / "brave_tui"
    extension_root.mkdir(parents=True, exist_ok=True)
    (extension_root / "config.yaml").write_text("key: value\n", encoding="utf-8")
    resources = extension_root / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    screens = resources / "screens"
    screens.mkdir(parents=True, exist_ok=True)
    (screens / "main.tcss").write_text("#header { color: red; }\n", encoding="utf-8")
    manifest = ExtensionManifest(
        name="brave_tui",
        version="1.0.0",
        entry_point="tui_ext:TuiExtension",
        source_path=extension_root / "extension.yaml",
    )
    registry = ExtensionRegistry()
    registry.register(manifest)
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    runtime.create_app()

    assert not any(
        "stylesheet rejected for brave_tui" in str(item.get("text", ""))
        for item in runtime.notifications.list_items()
    )


def test_hot_load_extension_initializes_with_defaults_and_overrides(tmp_path, monkeypatch):
    class _SpyExtension:
        def __init__(self) -> None:
            self.config = None

        def on_initialize(self, config=None) -> None:  # noqa: ANN001
            self.config = dict(config or {})

        def provide_services(self, _context) -> dict[str, object]:  # noqa: ANN001
            return {}

        def run(self, _context):  # noqa: ANN001
            return []

    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="odcs-contracts",
        version="1.0.0",
        entry_point="odcs_contracts_ext:OdcsContractsExtension",
        source_path=tmp_path / "extensions" / "odcs" / "extension.yaml",
    )
    spy = _SpyExtension()
    monkeypatch.setattr(tui_runtime_module, "load_extension", lambda _manifest: spy)
    monkeypatch.setattr(
        runtime,
        "_read_extension_defaults",
        lambda _manifest: {"auth_provider": "marketplace", "api_base_env": "int"},
    )
    monkeypatch.setattr(
        runtime,
        "_read_extension_overrides",
        lambda _name: {"auth_provider": "lcap"},
    )

    runtime._hot_load_extension(manifest)  # noqa: SLF001 - lifecycle behavior under test

    assert spy.config == {"auth_provider": "lcap", "api_base_env": "int"}


def test_write_extension_overrides_persists_nested_structure(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    runtime._write_extension_overrides(  # noqa: SLF001 - testing helper behavior
        "auth",
        {
            "providers.marketplace.flow": "device_code",
            "providers.marketplace.client_id": "abc",
            "token_url": "https://example/token",
        },
    )

    config_path = runtime._brave_home_root() / "config.yaml"  # noqa: SLF001
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    auth_section = payload["extensions"]["auth"]

    assert auth_section["providers"]["marketplace"]["flow"] == "device_code"
    assert auth_section["providers"]["marketplace"]["client_id"] == "abc"
    assert auth_section["token_url"] == "https://example/token"

    flattened = runtime._read_extension_overrides("auth")  # noqa: SLF001 - testing helper behavior
    assert flattened["providers.marketplace.flow"] == "device_code"
    assert flattened["providers.marketplace.client_id"] == "abc"


def test_extensions_settings_empty_state_opens_popup(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _PopupApp()

    message = runtime._extensions_settings(app, [])  # noqa: SLF001 - command is no longer registered

    assert message == "choose extension: /extension:settings general"
    assert app.popup_title == "Extension Settings"
    assert "No loaded extensions discovered beyond framework settings." in app.popup_markdown
    assert "/extension:settings general" in app.popup_markdown


def test_hot_load_context_copies_service_registry_entries(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    services = ServiceRegistry()
    marker = object()
    services.add("engine.registry", ExtensionRegistry())
    services.add("sample.service", marker)
    runtime.bind_services(services)

    snapshot = runtime._context_services_for_hot_load()  # noqa: SLF001 - verify hot-load wiring

    assert isinstance(snapshot, ServiceRegistry)
    assert snapshot.get("sample.service") is marker
    assert "tui.sdk" in snapshot


def test_extensions_disable_stops_hot_loaded_extension_before_teardown(tmp_path):
    class _StopSpy:
        def __init__(self) -> None:
            self.stop_calls = 0

        def on_stop(self) -> None:
            self.stop_calls += 1

    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    stop_spy = _StopSpy()
    runtime._hot_loaded_extensions["auth"] = stop_spy  # noqa: SLF001 - lifecycle setup
    runtime._capability_handlers["auth.work"] = ("auth", object())  # noqa: SLF001 - lifecycle setup

    message = runtime.commands.execute("/extension:disable", _ReloadApp(), ["auth"])

    assert message == "disabled extension auth; restarting tui"
    assert stop_spy.stop_calls == 1
    assert runtime._hot_loaded_extensions == {}  # noqa: SLF001 - teardown contract
    assert "auth.work" not in runtime._capability_handlers  # noqa: SLF001 - teardown contract


def test_reload_cleans_disabled_hot_loaded_extensions(tmp_path, monkeypatch):
    class _StopSpy:
        def __init__(self) -> None:
            self.stop_calls = 0

        def on_stop(self) -> None:
            self.stop_calls += 1

    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)
    runtime._set_extension_disabled("auth", True)  # noqa: SLF001 - lifecycle setup

    stop_spy = _StopSpy()
    runtime._hot_loaded_extensions["auth"] = stop_spy  # noqa: SLF001 - lifecycle setup

    monkeypatch.setattr(runtime, "_recorded_extension_sources", lambda: ["local:/tmp/unused"])
    monkeypatch.setattr(runtime, "_discover_manifests_from_source", lambda _source, _registry: [])

    summary = runtime._reload_extensions_now()  # noqa: SLF001 - lifecycle behavior under test

    assert summary == "reload complete: no new extensions found"
    assert stop_spy.stop_calls == 1
    assert registry.has("auth") is False
    assert "auth" not in runtime._hot_loaded_extensions  # noqa: SLF001 - teardown contract


def test_reload_reloads_existing_source_extension(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="odcs-contracts",
        description="ODCS contract extension",
        version="1.0",
        entry_point="odcs_contracts_ext:OdcsContractsExtension",
    )
    registry = ExtensionRegistry()
    registry.register(manifest)
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    hot_load_calls: list[str] = []
    monkeypatch.setattr(runtime, "_recorded_extension_sources", lambda: ["local:/tmp/odcs"])
    monkeypatch.setattr(
        runtime,
        "_discover_manifests_from_source",
        lambda _source, _registry: [manifest],
    )
    monkeypatch.setattr(
        runtime,
        "_hot_load_extension",
        lambda loaded_manifest: hot_load_calls.append(loaded_manifest.name),
    )

    summary = runtime._reload_extensions_now()  # noqa: SLF001 - lifecycle behavior under test

    assert summary == "reload complete: reloaded 1 extension(s)"
    assert hot_load_calls == ["odcs-contracts"]
    assert registry.has("odcs-contracts") is True


def test_extensions_disable_marks_extension_and_restarts(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    message = runtime.commands.execute("/extension:disable", app, ["auth"])

    assert message == "disabled extension auth; restarting tui"
    assert app.exit_called is True
    assert registry.has("auth") is False
    assert registry.remove_calls == ["auth"]
    disabled_file = runtime._extensions_disabled_file()  # noqa: SLF001 - verify disabled persistence
    assert "auth" in disabled_file.read_text(encoding="utf-8")


def test_extensions_enable_removes_disabled_flag_and_restarts(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    disabled_file = runtime._extensions_disabled_file()  # noqa: SLF001 - test setup
    disabled_file.parent.mkdir(parents=True, exist_ok=True)
    disabled_file.write_text("auth\n", encoding="utf-8")

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: _Registry({"auth": manifest}),
    )

    message = runtime.commands.execute("/extension:enable", app, ["auth"])

    assert message == "enabled extension auth; restarting tui"
    assert app.exit_called is True
    assert disabled_file.exists() is False


def test_extensions_enable_reports_already_enabled(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: _Registry({"auth": manifest}),
    )

    message = runtime.commands.execute("/extension:enable", object(), ["auth"])

    assert message == "extension already enabled: auth"


def test_extensions_remove_requires_mode_choice(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    message = runtime.commands.execute("/extension:remove", object(), ["auth"])

    assert "choose removal mode" in message


def test_extensions_remove_keep_settings_removes_source_and_restarts(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: _Registry({"auth": manifest}),
    )

    runtime._write_extension_overrides("auth", {"client_id": "abc"})  # noqa: SLF001 - setup
    message = runtime.commands.execute(
        "/extension:remove",
        app,
        ["auth", "keep-settings"],
    )

    assert message == "removed extension auth (kept settings); restarting tui"
    assert app.exit_called is True
    assert registry.has("auth") is False
    assert registry.remove_calls == ["auth"]
    assert store.exists() is False
    assert runtime._read_extension_overrides("auth") == {"client_id": "abc"}  # noqa: SLF001


def test_extensions_remove_purge_clears_overrides(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: _Registry({"auth": manifest}),
    )

    runtime._write_extension_overrides("auth", {"client_id": "abc"})  # noqa: SLF001 - setup
    message = runtime.commands.execute(
        "/extension:remove",
        app,
        ["auth", "purge"],
    )

    assert message == "removed extension auth (purged settings); restarting tui"
    assert app.exit_called is True
    assert registry.has("auth") is False
    assert registry.remove_calls == ["auth"]
    assert runtime._read_extension_overrides("auth") == {}  # noqa: SLF001


def test_reload_requires_confirm_warning(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    message = runtime.commands.execute("/reload", object(), [])

    assert message.startswith("warning: /reload")


def test_reload_confirm_restarts_tui_immediately(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: no new extensions found",
    )

    message = runtime.commands.execute("/reload", app, ["confirm"])

    assert message == "reload complete: no new extensions found; restarting tui"
    assert app.exit_called is True


def test_reload_queues_while_workers_are_running(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 1)

    async def _wait_for_idle() -> None:
        return

    monkeypatch.setattr(runtime.runtime_workers, "wait_for_idle", _wait_for_idle)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: added 1 extension(s)",
    )

    async def _scenario() -> None:
        message = runtime.commands.execute("/reload", app, ["confirm"])
        assert message == "reload queued: waiting for 1 active worker(s)"
        await asyncio.sleep(0)
        await asyncio.sleep(0)

    asyncio.run(_scenario())

    assert "reload:waiting" in app.runtime_centers
    assert "reload complete: added 1 extension(s); restarting tui" in app.footer_messages
    assert app.exit_called is True


def test_settings_change_reloads_immediately_when_idle(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: no new extensions found",
    )

    message = runtime._after_settings_change("auth", "flow", "saved")  # noqa: SLF001

    assert message == (
        "saved setting auth.flow; reload complete: no new extensions found; restarting tui"
    )
    assert runtime._restart_requested is True  # noqa: SLF001


def test_settings_change_posts_reload_notification_after_workers_complete(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 1)

    async def _wait_for_idle() -> None:
        return

    notifications: list[tuple[str, str, str, str | None]] = []

    monkeypatch.setattr(runtime.runtime_workers, "wait_for_idle", _wait_for_idle)
    monkeypatch.setattr(
        runtime,
        "push_notification",
        lambda severity, source, text, action_command=None: notifications.append(
            (severity, source, text, action_command)
        ),
    )

    async def _scenario() -> None:
        message = runtime._after_settings_change("auth", "flow", "saved")  # noqa: SLF001
        assert "reload reminder will be posted" in message
        await asyncio.sleep(0)
        await asyncio.sleep(0)

    asyncio.run(_scenario())

    assert notifications == [
        (
            "warning",
            "settings",
            "settings changed; run /reload confirm to apply updates",
            "/reload confirm",
        )
    ]
    assert "settings updated; run /reload confirm to apply updates" in app.footer_messages


def test_settings_change_stages_reload_until_finalize_when_deferred(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: no new extensions found",
    )

    staged = runtime._after_settings_change(  # noqa: SLF001
        "auth",
        "flow",
        "saved",
        defer_reload=True,
    )
    assert "reload check pending until settings popup closes" in staged
    assert runtime._restart_requested is False  # noqa: SLF001

    final = runtime.finalize_settings_changes()
    assert final == "settings changed; reload complete: no new extensions found; restarting tui"
    assert runtime._restart_requested is True  # noqa: SLF001


def test_finalize_settings_changes_queues_notification_when_workers_running(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 1)

    async def _wait_for_idle() -> None:
        return

    notifications: list[tuple[str, str, str, str | None]] = []
    monkeypatch.setattr(runtime.runtime_workers, "wait_for_idle", _wait_for_idle)
    monkeypatch.setattr(
        runtime,
        "push_notification",
        lambda severity, source, text, action_command=None: notifications.append(
            (severity, source, text, action_command)
        ),
    )

    runtime._after_settings_change("auth", "flow", "saved", defer_reload=True)  # noqa: SLF001

    async def _scenario() -> None:
        message = runtime.finalize_settings_changes()
        assert "reload reminder will be posted" in message
        await asyncio.sleep(0)
        await asyncio.sleep(0)

    asyncio.run(_scenario())

    assert notifications == [
        (
            "warning",
            "settings",
            "settings changed; run /reload confirm to apply updates",
            "/reload confirm",
        )
    ]


def test_extensions_install_copies_local_source_to_managed_home_and_reloads(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    source_dir = tmp_path / "dummy-extension"
    _write_test_extension(source_dir, name="dummy")
    source = f"local:{source_dir}"

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: added 1 extension(s)",
    )

    message = runtime.commands.execute("/extension:install", object(), [source])

    managed_dir = runtime._managed_extensions_root() / "local" / "dummy-extension"  # noqa: SLF001
    expected_source = f"local:{managed_dir}"

    assert message == (
        f"installed extension source: {expected_source}; reload complete: added 1 extension(s)"
    )
    assert (managed_dir / "extension.yaml").is_file()

    store = runtime._extensions_sources_file()  # noqa: SLF001 - test reads recorded source
    assert expected_source in store.read_text(encoding="utf-8")


def test_extensions_install_extracts_zip_source_to_managed_home(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    source_dir = tmp_path / "zip-extension"
    _write_test_extension(source_dir, name="zipdemo")
    archive = tmp_path / "zipdemo.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        for path in source_dir.rglob("*"):
            zipped.write(path, arcname=path.relative_to(source_dir))

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: added 1 extension(s)",
    )

    message = runtime.commands.execute("/extension:install", object(), [f"local:{archive}"])

    managed_dir = runtime._managed_extensions_root() / "local" / "zipdemo"  # noqa: SLF001
    expected_source = f"local:{managed_dir}"

    assert message.startswith(f"installed extension source: {expected_source};")
    assert (managed_dir / "extension.yaml").is_file()


def test_extensions_install_extracts_local_wheel_to_managed_home(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    source_dir = tmp_path / "wheel-extension"
    _write_test_extension(source_dir, name="wheeldemo")
    wheel = tmp_path / "wheeldemo-1.0.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as zipped:
        for path in source_dir.rglob("*"):
            zipped.write(path, arcname=path.relative_to(source_dir))

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: added 1 extension(s)",
    )

    message = runtime.commands.execute("/extension:install", object(), [f"local:{wheel}"])

    managed_dir = runtime._managed_extensions_root() / "local" / "wheeldemo-1.0.0-py3-none-any"  # noqa: SLF001
    expected_source = f"local:{managed_dir}"

    assert message.startswith(f"installed extension source: {expected_source};")
    assert (managed_dir / "extension.yaml").is_file()


def test_extensions_install_requires_supported_prefix(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    source_dir = tmp_path / "extension"
    _write_test_extension(source_dir, name="plain")

    message = runtime.commands.execute("/extension:install", object(), [str(source_dir)])

    assert message == (
        "extension source validation failed: extension source must use one of: "
        "local:<path>, pypi:<package>, or git:<url>"
    )


def test_updates_install_extension_delegates_to_extension_install(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    recorded: list[list[str]] = []

    def fake_extension_install(args: list[str]) -> str:
        recorded.append(list(args))
        return "installed"

    monkeypatch.setattr(runtime, "_extensions_install", fake_extension_install)

    message = runtime.commands.execute(
        "/updates:install",
        object(),
        ["extension", "auth", "1.2.3"],
    )

    assert message == "installed"
    assert recorded == [["pypi:brave-extension-auth==1.2.3"]]


def test_runtime_bind_services_publishes_update_notifications(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    class _Notifier:
        def check(self, current_cli_version, extension_versions):  # noqa: ANN001
            assert extension_versions == {}
            return [
                type(
                    "Action",
                    (),
                    {
                        "text": "CLI update available",
                        "action_command": "/updates:install cli --tag v1.2.0",
                    },
                )()
            ]

    runtime._update_notifier = _Notifier()  # noqa: SLF001

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())

    runtime.bind_services(services)

    items = runtime.notifications.list_items()
    assert len(items) == 1
    assert items[0]["source"] == "updates"
    assert items[0]["action_command"] == "/updates:install cli --tag v1.2.0"


def test_runtime_bind_services_respects_general_update_repository_and_disable_flag(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._write_general_overrides(  # noqa: SLF001 - test setup
        {
            "general.update.repository": "acme/custom-brave",
            "general.update.check.enabled": False,
            "general.update.check.interval_hours": 4,
        }
    )

    class _Notifier:
        def __init__(self) -> None:
            self.repository = ""
            self.check_called = False

        def set_repository(self, repository: str) -> None:
            self.repository = repository

        def check(self, current_cli_version, extension_versions):  # noqa: ANN001
            self.check_called = True
            return []

    notifier = _Notifier()
    runtime._update_notifier = notifier  # noqa: SLF001

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    runtime.bind_services(services)

    assert notifier.repository == ""
    assert notifier.check_called is False


def test_runtime_bind_services_applies_general_update_repository(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._write_general_overrides(  # noqa: SLF001 - test setup
        {
            "general.update.repository": "acme/custom-brave",
            "general.update.check.enabled": True,
            "general.update.check.interval_hours": 4,
        }
    )

    class _Notifier:
        def __init__(self) -> None:
            self.repository = ""
            self.check_called = False

        def set_repository(self, repository: str) -> None:
            self.repository = repository

        def check(self, current_cli_version, extension_versions):  # noqa: ANN001
            self.check_called = True
            return []

    notifier = _Notifier()
    runtime._update_notifier = notifier  # noqa: SLF001

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    runtime.bind_services(services)

    assert notifier.repository == "acme/custom-brave"
    assert notifier.check_called is True


def test_set_general_config_updates_master_login_timeout_settings(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    runtime.set_general_config(
        {
            "master_login.timeout_minutes": 20,
            "master_login.warn_before_minutes": 5,
        }
    )

    assert runtime._master_login_timeout_seconds == 1200.0  # noqa: SLF001 - behavior contract
    assert runtime._master_login_warn_before_seconds == 300.0  # noqa: SLF001 - behavior contract


def test_extensions_install_git_source_selects_nested_extension(tmp_path, monkeypatch):
    installer = ExtensionSourceInstaller(tmp_path / "managed")
    target = tmp_path / "managed" / "git" / "repo-extensions-foo"

    def fake_clone(command, **kwargs):
        repository_dir = Path(command[-1])
        _write_test_extension(repository_dir / "extensions" / "foo", name="nested")
        return type("Completed", (), {"returncode": 0, "stderr": "", "stdout": ""})()

    monkeypatch.setattr(extension_installer_module.subprocess, "run", fake_clone)
    installed = installer.install("git:https://example.com/repo.git#extensions/foo")

    assert installed == f"local:{target}"
    assert (target / "extension.yaml").is_file()
    assert not (target / "extensions").exists()


def test_extensions_install_git_source_rejects_unsafe_or_missing_folder(tmp_path):
    installer = ExtensionSourceInstaller(tmp_path / "managed")

    for source in (
        "git:https://example.com/repo.git#../outside",
        "git:https://example.com/repo.git#missing",
    ):
        with pytest.raises(ValueError):
            installer._selected_git_folder(tmp_path, source.rsplit("#", 1)[1])


def test_extensions_install_rejects_invalid_local_archive(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    wheel = tmp_path / "extension.whl"
    wheel.write_bytes(b"not an archive")

    message = runtime.commands.execute("/extension:install", object(), [f"local:{wheel}"])

    assert message.startswith("extension source validation failed: invalid zip source '")


def test_extensions_install_rejects_zip_with_parent_traversal(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("../escape/extension.yaml", "name: unsafe")

    message = runtime.commands.execute("/extension:install", object(), [f"local:{archive}"])

    assert message.startswith("extension source validation failed:")
    assert "unsafe path entry" in message


def test_extensions_remove_keep_settings_deletes_managed_install_directory(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime state wiring for unit test

    managed_dir = runtime._managed_extensions_root() / "local" / "auth"  # noqa: SLF001
    _write_test_extension(managed_dir, name="auth")

    source = f"local:{managed_dir}"
    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = _Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: _Registry({"auth": manifest}),
    )

    message = runtime.commands.execute(
        "/extension:remove",
        app,
        ["auth", "keep-settings"],
    )

    assert message == "removed extension auth (kept settings); restarting tui"
    assert managed_dir.exists() is False


def test_startup_reload_registers_test_command_on_first_bind(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source_dir = tmp_path / "managed" / "test"
    source_dir.parent.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)
    source_src_dir = source_dir / "src"
    source_src_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "extension.yaml").write_text(
        "\n".join(
            [
                "name: startup-probe",
                "description: startup probe extension",
                "version: 1.0.0",
                "entry_point: startup_probe_ext:StartupProbeExtension",
                "dependencies: []",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (source_src_dir / "startup_probe_ext.py").write_text(
        "\n".join(
            [
                "from brave.core.extensions import ExtensionContract",
                "",
                "class StartupProbeExtension(ExtensionContract):",
                "    def __init__(self) -> None:",
                "        super().__init__(name='startup-probe')",
                "",
                "    def run(self, context):",
                "        services = getattr(context, 'services', {}) or {}",
                "        get_service = getattr(services, 'get', None)",
                "        sdk = get_service('tui.sdk') if callable(get_service) else None",
                "        commands = getattr(sdk, 'commands', None)",
                "        if commands is not None and hasattr(commands, 'register'):",
                "            commands.register(",
                "                '/startup:probe',",
                "                description='startup probe',",
                "                handler=lambda _app, _args: 'ok',",
                "                allow_when_locked=True,",
                "            )",
                "        return []",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"local:{source_dir}\n", encoding="utf-8")

    services = ServiceRegistry()
    registry = ExtensionRegistry()
    registry.register(
        ExtensionManifest(
            name="http-client",
            description="http",
            version="1.0",
            entry_point="http_client:HttpClientExtension",
        )
    )
    registry.register(
        ExtensionManifest(
            name="auth",
            description="auth",
            version="1.0",
            entry_point="auth_ext:AuthExtension",
        )
    )
    registry.register(
        ExtensionManifest(
            name="tui",
            description="tui",
            version="0.1.0",
            entry_point="tui_ext:TuiExtension",
        )
    )
    services.add("engine.registry", registry)
    services.add("http.client", object())
    services.add("auth", object())

    runtime.bind_services(services)

    assert runtime.commands.exists("/startup:probe") is True


def test_extension_remove_unloads_registered_commands(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source_dir = tmp_path / "managed" / "probe"
    source_dir.parent.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)
    source_src_dir = source_dir / "src"
    source_src_dir.mkdir(parents=True, exist_ok=True)
    (source_dir / "extension.yaml").write_text(
        "\n".join(
            [
                "name: startup-probe",
                "description: startup probe extension",
                "version: 1.0.0",
                "entry_point: startup_probe_ext:StartupProbeExtension",
                "dependencies: []",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (source_src_dir / "startup_probe_ext.py").write_text(
        "\n".join(
            [
                "from brave.core.extensions import ExtensionContract",
                "",
                "class StartupProbeExtension(ExtensionContract):",
                "    def __init__(self) -> None:",
                "        super().__init__(name='startup-probe')",
                "",
                "    def run(self, context):",
                "        services = getattr(context, 'services', {}) or {}",
                "        get_service = getattr(services, 'get', None)",
                "        sdk = get_service('tui.sdk') if callable(get_service) else None",
                "        commands = getattr(sdk, 'commands', None)",
                "        if commands is not None and hasattr(commands, 'register'):",
                "            commands.register(",
                "                '/startup:probe',",
                "                description='startup probe',",
                "                handler=lambda _app, _args: 'ok',",
                "                allow_when_locked=True,",
                "            )",
                "        return []",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    store = runtime._extensions_sources_file()  # noqa: SLF001 - test setup
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"local:{source_dir}\n", encoding="utf-8")

    services = ServiceRegistry()
    registry = ExtensionRegistry()
    registry.register(
        ExtensionManifest(
            name="http-client",
            description="http",
            version="1.0",
            entry_point="http_client:HttpClientExtension",
        )
    )
    registry.register(
        ExtensionManifest(
            name="auth",
            description="auth",
            version="1.0",
            entry_point="auth_ext:AuthExtension",
        )
    )
    registry.register(
        ExtensionManifest(
            name="tui",
            description="tui",
            version="0.1.0",
            entry_point="tui_ext:TuiExtension",
        )
    )
    services.add("engine.registry", registry)
    services.add("http.client", object())
    services.add("auth", object())

    runtime.bind_services(services)
    assert runtime.commands.exists("/startup:probe") is True

    app = _ReloadApp()
    runtime._active_app = app  # noqa: SLF001 - runtime wiring for unit test
    message = runtime.commands.execute(
        "/extension:remove",
        app,
        ["startup-probe", "keep-settings"],
    )

    assert message == "removed extension startup-probe (kept settings); restarting tui"
    assert runtime.commands.exists("/startup:probe") is False


def test_extension_binds_context_services_to_runtime(tmp_path):
    ext = TuiExtension()
    ext.on_initialize({"interactive": False, "home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add(
        "secrets.store",
        SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=True),
    )

    ext.provide_services(_Context(services))

    message = ext._runtime_service.runtime().unlock_master_key("anything")  # noqa: SLF001
    assert message == "master key accepted"
