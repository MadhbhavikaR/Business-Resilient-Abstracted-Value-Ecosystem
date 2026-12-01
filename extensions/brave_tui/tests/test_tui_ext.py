"""Tests for TUI extension lifecycle and runtime wiring."""

import asyncio
import logging
from pathlib import Path
import zipfile

import yaml

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.extensions import ExtensionManifest, ExtensionRegistry
from brave.core.extensions.managed_venv import ManagedExtensionVenv
from brave.core.secrets import SessionSecretStore
from brave.engine.owner_scoped_service import OwnerScopedService
from brave.engine.services import ServiceRegistry
from brave_tui.brave_tui_tui_ext import TuiExtension
import brave_tui.tui_runtime_pkg.brave_tui_tui_runtime as tui_runtime_module
import pytest
from brave_tui.tui_runtime_pkg.brave_tui_extension_source_installer import ExtensionSourceInstaller
import brave_tui.tui_runtime_pkg.brave_tui_extension_source_installer as extension_installer_module
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime
from doubles.extensions.brave_tui.auth_client_stub import AuthClientStub
from doubles.extensions.brave_tui.call_from_thread_app import CallFromThreadApp
from doubles.extensions.brave_tui.cancel_app import CancelApp
from doubles.extensions.brave_tui.cancelled_auth_client_stub import CancelledAuthClientStub
from doubles.extensions.brave_tui.context import Context
from doubles.extensions.brave_tui.extensions_page_app import ExtensionsPageApp
from doubles.extensions.brave_tui.list_providers_auth_client_stub import ListProvidersAuthClientStub
from doubles.extensions.brave_tui.logs_page_app import LogsPageApp
from doubles.extensions.brave_tui.manifest_stub import ManifestStub
from doubles.extensions.brave_tui.popup_app import PopupApp
from doubles.extensions.brave_tui.providers_auth_client_stub import ProvidersAuthClientStub
from doubles.extensions.brave_tui.registry import Registry
from doubles.extensions.brave_tui.reload_app import ReloadApp
from doubles.extensions.brave_tui.render_workspace_app import RenderWorkspaceApp
from doubles.extensions.brave_tui.run_exit_app import RunExitApp
from doubles.extensions.brave_tui.run_reload_app import RunReloadApp
from doubles.extensions.brave_tui.spy_extension import SpyExtension
from doubles.extensions.brave_tui.stale_chrome_app import StaleChromeApp
from doubles.extensions.brave_tui.status_completion_provider import StatusCompletionProvider
from doubles.extensions.brave_tui.stop_spy import StopSpy
from doubles.extensions.brave_tui.threaded_auth_client_stub import ThreadedAuthClientStub
from doubles.extensions.brave_tui.update_notifier_stub import UpdateNotifierStub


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
        lambda _self, current_cli_version=None, extension_versions=None, http_client=None: [],
    )


def test_provide_services_exposes_sdk_and_runtime_is_lazy():
    ext = TuiExtension()
    ext.on_initialize({"interactive": False, "home_root": "~/.brave/tui-test"})
    services = ext.provide_services(context=None)
    assert "tui.sdk" in services
    assert isinstance(services["tui.sdk"], OwnerScopedService)
    state = services["tui.sdk"].factory("brave_tui").breadcrumbs.create("Help", "Root")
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
        "/session:cancel",
        "/help",
        "/tui:help",
        "/quit",
        "/tui:quit",
        "/login",
    }.issubset(commands)
    assert "/log" not in commands
    assert {
        "/session:retry",
        "/session:list",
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
    runtime._maybe_load_recorded_sources_on_startup()
    app = runtime.create_app()

    assert "reload failed:" in app.startup_message


def test_runtime_bind_services_does_not_reload_sources(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    calls: list[str] = []
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: calls.append("reload") or "reload complete: no recorded sources",
    )

    runtime.bind_services(services)

    assert calls == []


def test_runtime_run_loads_recorded_sources_once(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    calls: list[str] = []
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: calls.append("reload") or "reload complete: no recorded sources",
    )
    monkeypatch.setattr(runtime, "create_app", lambda: RunExitApp())
    runtime.bind_services(services)

    runtime.run()
    runtime.run()

    assert calls == ["reload"]


def test_runtime_registers_markdown_manuals(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    assert "# /status" in runtime.commands.man_page("/status")


def test_runtime_run_clears_active_app_after_exit(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    fake = RunExitApp()

    def _create_app():
        runtime._active_app = fake
        return fake

    monkeypatch.setattr(runtime, "create_app", _create_app)

    runtime.run()

    assert fake.run_called is True
    assert runtime._active_app is None


def test_runtime_run_restarts_when_requested(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    first = RunReloadApp(runtime)
    second = RunExitApp()
    apps = [first, second]

    def _create_app():
        app = apps.pop(0)
        runtime._active_app = app
        return app

    monkeypatch.setattr(runtime, "create_app", _create_app)

    runtime.run()

    assert first.run_called is True
    assert second.run_called is True
    assert runtime._active_app is None


def test_runtime_sync_chrome_ignores_missing_footer(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    runtime._active_app = StaleChromeApp()

    runtime.set_status_contribution("test", "left", "contracts:ready")
    runtime.clear_status_contribution("test", "left")
    status_entries = runtime.logs.list_items()

    assert any(
        "[status:set] extension=test slot=left text=contracts:ready" in str(entry.get("message", ""))
        for entry in status_entries
    )
    assert any(
        "[status:clear] extension=test slot=left text=contracts:ready" in str(entry.get("message", ""))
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


def test_session_cancel_clears_workspace_and_keeps_master_lock(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    app = CancelApp()
    message = runtime.commands.execute("/session:cancel", app, [])

    assert message
    assert app.workspace_cleared is True
    assert app.locked_mode is True
    assert runtime.surfaces.mounted_ids() == set()


def test_logs_and_log_commands_route_to_runtime_trace_surface(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    app = LogsPageApp()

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
    runtime._general_config = {"general.log.file.path": str(configured)}

    resolved = runtime._general_file_log_path()

    assert resolved == configured


def test_read_general_file_log_entries_reads_configured_file_path(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    log_path = tmp_path / "runtime.log"
    log_path.write_text(
        "\n".join(
            (
                "2026-10-28 18:51:27,902 INFO     brave.tui.footer: footer status: logs: 12 item(s)",
                "2026-10-28 18:51:28,039 WARNING  brave.tui.styles: stylesheet rejected",
            )
        ),
        encoding="utf-8",
    )
    runtime._general_config = {"general.log.file.path": str(log_path)}

    entries = runtime._read_general_file_log_entries()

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
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == ["copilot"]


def test_runtime_login_with_provider_runs_async_when_app_supports_call_from_thread(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = ThreadedAuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = CallFromThreadApp()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login started: copilot"
    assert auth_stub.done.wait(1.0)
    assert auth_stub.calls == ["copilot"]
    assert app.messages and "login started for provider 'copilot'" in app.messages[0]


def test_runtime_login_with_provider_returns_cancelled_message(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add("auth", CancelledAuthClientStub())
    runtime.bind_services(services)

    message = runtime.commands.execute("/login", object(), ["copilot"])

    assert message == "login cancelled for provider 'copilot'"


def test_runtime_login_provider_lookup_is_case_insensitive(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = AuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["Copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == ["copilot"]


def test_runtime_login_provider_lookup_supports_list_providers(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    auth_stub = ListProvidersAuthClientStub()
    services = ServiceRegistry()
    services.add("auth", auth_stub)
    runtime.bind_services(services)

    app = object()
    message = runtime.commands.execute("/login", app, ["copilot"])

    assert message == "provider login accepted: copilot"
    assert auth_stub.calls == ["copilot"]


def test_runtime_command_argument_suggestions_for_login_provider_prefix(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add(
        "auth",
        ProvidersAuthClientStub(
            {
                "copilot": {"flow": "device_code"},
                "marketplace": {"flow": "device_code"},
            }
        ),
    )
    runtime.bind_services(services)

    suggestions = runtime.command_argument_suggestions("/login", "co")

    assert suggestions == [("/login copilot", "Auth provider")]


def test_runtime_command_argument_suggestions_for_auth_check_provider(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    services = ServiceRegistry()
    services.add("auth", ProvidersAuthClientStub({"copilot": {}, "marketplace": {}}))
    runtime.bind_services(services)

    assert runtime.command_argument_suggestions("/auth:check", "mar") == [
        ("/auth:check marketplace", "Auth provider")
    ]


def test_runtime_command_argument_suggestions_for_reload_confirm(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    assert runtime.command_argument_suggestions("/reload", " c") == [("/reload confirm", "Confirm reload")]


def test_runtime_command_argument_suggestions_for_session_delete_confirm(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    assert runtime.command_argument_suggestions("/session:delete", "work ") == [
        ("/session:delete work confirm", "Confirm delete")
    ]


def test_runtime_command_argument_suggestions_ignore_non_login_commands(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    suggestions = runtime.command_argument_suggestions("/status", "")

    assert suggestions == []


def test_runtime_prefix_completer_suggests_for_its_prefix_only(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    runtime.register_prefix_completer("!", lambda raw: [(f"{raw}ls", "Command")])

    assert runtime.prefix_completions("!l") == [("!lls", "Command")]
    assert runtime.prefix_completions("/status") == []


def test_runtime_prefix_completer_rejects_slash_prefix(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path)})

    with pytest.raises(ValueError, match="must not start with"):
        runtime.register_prefix_completer("/", lambda raw: [])


def test_runtime_registered_completion_provider_adds_suggestions(tmp_path):
    provider = StatusCompletionProvider()
    runtime = TuiRuntime({"home_root": str(tmp_path)})
    runtime.register_completion_provider(provider)
    runtime.register_completion_provider(provider)

    suggestions = runtime.command_argument_suggestions("/status", "")

    assert suggestions == [("/status --json", "JSON output")]


def test_non_tty_mode_is_skipped_by_default(monkeypatch):
    ext = TuiExtension()
    ext.on_initialize({"interactive": True, "interactive_non_tty": False})
    monkeypatch.setattr("sys.stdout.isatty", lambda: False)
    assert ext.run(context=None) == []


def _hide_agents_sdk(monkeypatch):
    real_find_spec = tui_runtime_module.importlib.util.find_spec

    def find_spec(name, *args, **kwargs):
        if name == "brave_agents_sdk":
            return None
        return real_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(tui_runtime_module.importlib.util, "find_spec", find_spec)


def test_extensions_list_routes_to_page_and_includes_description(tmp_path, monkeypatch):
    _hide_agents_sdk(monkeypatch)
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    services = ServiceRegistry()
    services.add("engine.registry", Registry({"auth": manifest}))
    runtime.bind_services(services)

    app = ExtensionsPageApp()
    message = runtime.commands.execute("/extensions:list", app, [])

    assert message == "extensions: 2 loaded, 0 source(s)"
    assert app.entries is not None
    assert app.entries[0]["name"] == "general"
    assert app.entries[1]["name"] == "auth"
    assert app.entries[1]["description"] == "Auth token provider"


def test_extensions_list_uses_recorded_sources_without_registry(tmp_path, monkeypatch):
    _hide_agents_sdk(monkeypatch)
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    sources_file = runtime._extensions_sources_file()
    sources_file.parent.mkdir(parents=True, exist_ok=True)
    sources_file.write_text("local:/tmp/ext-a\nlocal:/tmp/ext-b\n", encoding="utf-8")

    app = ExtensionsPageApp()
    message = runtime.commands.execute("/extensions:list", app, [])

    assert message == "extensions: 1 loaded, 2 source(s)"
    assert app.entries is not None
    assert app.entries[0]["name"] == "general"
    assert app.sources == ["local:/tmp/ext-a", "local:/tmp/ext-b"]


def test_no_argument_command_rejects_extra_text_without_running(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    app = ExtensionsPageApp()
    message = runtime.commands.execute("/extensions:list", app, ["/copilot"])

    assert message == "This command takes no arguments. Remove: /copilot"
    assert app.entries is None


def test_general_settings_can_be_set_and_reset_via_extension_commands(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    saved = runtime.commands.execute(
        "/extension:set",
        app=None,
        args=["general", "general.log.file.enabled", "true"],
    )
    assert "saved setting general.general.log.file.enabled" in saved

    config_file = runtime._brave_home_root() / "config.yaml"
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


def test_shared_files_ttl_setting_is_set_and_read_in_seconds(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    # 3600 minutes default, expressed in seconds
    assert runtime._shared_file_ttl_seconds() == 216000.0

    saved = runtime.commands.execute(
        "/extension:set",
        app=None,
        args=["general", "general.shared_files.ttl_minutes", "120"],
    )
    assert "saved setting general.general.shared_files.ttl_minutes" in saved
    assert runtime._shared_file_ttl_seconds() == 7200.0


def test_extension_settings_general_opens_framework_settings_popup(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = PopupApp()

    message = runtime.commands.execute("/extension:settings", app, ["general"])

    assert message == "settings opened: general"
    assert app.popup_title == "Settings: general"
    assert "general.log.file.enabled" in app.popup_markdown
    assert "general.master_login.timeout_minutes" in app.popup_markdown
    assert "general.master_login.warn_before_minutes" in app.popup_markdown
    assert "general.update.repository" in app.popup_markdown
    assert "general.update.check.enabled" in app.popup_markdown
    assert "general.update.check.interval_hours" in app.popup_markdown
    assert "general.shared_files.ttl_minutes" in app.popup_markdown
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

    manifest_stub = ManifestStub("auth", str(source_dir / "extension.yaml"))
    defaults = runtime._read_extension_defaults(manifest_stub)
    descriptions = runtime._read_extension_setting_descriptions(
        manifest_stub,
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

    defaults = runtime._read_extension_defaults(ManifestStub("auth", str(source_dir / "extension.yaml")))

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

    manifest_stub = ManifestStub("lcap-control", str(manifest_dir / "extension.yaml"))
    defaults = runtime._read_extension_defaults(manifest_stub)
    descriptions = runtime._read_extension_setting_descriptions(
        manifest_stub,
        defaults,
        {},
    )

    assert defaults["auth_provider"] == "marketplace"
    assert defaults["api_base_url"] == "https://registration.example"
    assert descriptions["auth_provider"] == "Auth provider used for registration and governance calls."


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

    assert runtime._validate_extension_style_sheet("odcs-contracts", valid_css) == []
    violations = runtime._validate_extension_style_sheet("odcs-contracts", invalid_css)
    assert any("restricted shell token" in item for item in violations)
    assert any("must use 'odcs-contracts-' prefix" in item for item in violations)


def test_extension_stylesheet_validation_ignores_declaration_values_in_multiline_rules(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    multiline_css = """
    #odcs-contracts-panel {
        border: round #6fc7ff;
        color: red;
    }
    .odcs-contracts-table {
        scrollbar-color: #c7b8ea;
    }
    """

    assert runtime._validate_extension_style_sheet("odcs-contracts", multiline_css) == []


def test_auth_stylesheets_satisfy_extension_selector_contract(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    repo_root = Path(__file__).resolve().parents[3]
    css_paths = sorted((repo_root / "extensions/brave-auth/src").rglob("*.tcss"))
    assert css_paths, "auth extension must ship TCSS files"

    for css_path in css_paths:
        css_text = css_path.read_text(encoding="utf-8")
        assert runtime._validate_extension_style_sheet("brave-auth", css_text) == []


def test_extension_style_scope_names_the_workspace_widget_type():
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget

    # Textual scopes rules by widget type name; an id such as "#workspace" matches nothing.
    assert TuiRuntime._EXTENSION_STYLE_SCOPE == WorkspaceWidget.__name__


def test_component_playground_stylesheets_satisfy_extension_selector_contract(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    repo_root = Path(__file__).resolve().parents[3]
    playground_src = repo_root / "examples/extensions/component-playground/src"
    css_paths = sorted(playground_src.rglob("*.tcss"))

    assert css_paths
    for css_path in css_paths:
        css_text = css_path.read_text(encoding="utf-8")
        violations = runtime._validate_extension_style_sheet("component-playground", css_text)
        assert violations == [], css_path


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
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="odcs-contracts",
        version="1.0.0",
        entry_point="odcs_contracts_ext:OdcsContractsExtension",
        source_path=tmp_path / "extensions" / "odcs" / "extension.yaml",
    )
    spy = SpyExtension()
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

    runtime._hot_load_extension(manifest)

    assert spy.config == {"auth_provider": "lcap", "api_base_env": "int"}


def test_write_extension_overrides_persists_nested_structure(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    runtime._write_extension_overrides(
        "auth",
        {
            "providers.marketplace.flow": "device_code",
            "providers.marketplace.client_id": "abc",
            "token_url": "https://example/token",
        },
    )

    config_path = runtime._brave_home_root() / "config.yaml"
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    auth_section = payload["extensions"]["auth"]

    assert auth_section["providers"]["marketplace"]["flow"] == "device_code"
    assert auth_section["providers"]["marketplace"]["client_id"] == "abc"
    assert auth_section["token_url"] == "https://example/token"

    flattened = runtime._read_extension_overrides("auth")
    assert flattened["providers.marketplace.flow"] == "device_code"
    assert flattened["providers.marketplace.client_id"] == "abc"


def test_extensions_settings_empty_state_opens_popup(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = PopupApp()

    message = runtime._extensions_settings(app, [])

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

    snapshot = runtime._context_services_for_hot_load("sample-ext")

    assert isinstance(snapshot, ServiceRegistry)
    assert snapshot.get("sample.service") is marker
    assert "tui.sdk" in snapshot


def test_workspace_page_uses_owner_name_as_label(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = RenderWorkspaceApp()

    runtime._active_app = app
    runtime.show_workspace_markdown_page(title="Page", markdown="# x", owner="lcap-sttm")
    runtime.show_workspace_markdown_page(title="Page", markdown="# x")

    assert [call["title"] for call in app.rendered] == ["lcap-sttm", "Page"]


def test_extensions_disable_stops_hot_loaded_extension_before_teardown(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    stop_spy = StopSpy()
    runtime._hot_loaded_extensions["auth"] = stop_spy
    runtime._capability_handlers["auth.work"] = ("auth", object())

    message = runtime.commands.execute("/extension:disable", ReloadApp(), ["auth"])

    assert message == "disabled extension auth; restarting tui"
    assert stop_spy.stop_calls == 1
    assert runtime._hot_loaded_extensions == {}
    assert "auth.work" not in runtime._capability_handlers


def test_reload_cleans_disabled_hot_loaded_extensions(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)
    runtime._set_extension_disabled("auth", True)

    stop_spy = StopSpy()
    runtime._hot_loaded_extensions["auth"] = stop_spy

    monkeypatch.setattr(runtime, "_recorded_extension_sources", lambda: ["local:/tmp/unused"])
    monkeypatch.setattr(runtime, "_discover_manifests_from_source", lambda _source, _registry: [])

    summary = runtime._reload_extensions_now()

    assert summary == "reload complete: no new extensions found"
    assert stop_spy.stop_calls == 1
    assert registry.has("auth") is False
    assert "auth" not in runtime._hot_loaded_extensions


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

    summary = runtime._reload_extensions_now()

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
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)
    app = ReloadApp()
    runtime._active_app = app

    message = runtime.commands.execute("/extension:disable", app, ["auth"])

    assert message == "disabled extension auth; restarting tui"
    assert app.exit_called is True
    assert registry.has("auth") is False
    assert registry.remove_calls == ["auth"]
    disabled_file = runtime._extensions_disabled_file()
    assert "auth" in disabled_file.read_text(encoding="utf-8")


def test_extensions_enable_removes_disabled_flag_and_restarts(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app

    disabled_file = runtime._extensions_disabled_file()
    disabled_file.parent.mkdir(parents=True, exist_ok=True)
    disabled_file.write_text("auth\n", encoding="utf-8")

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()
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
        lambda _sources, known=None: Registry({"auth": manifest}),
    )

    message = runtime.commands.execute("/extension:enable", app, ["auth"])

    assert message == "enabled extension auth; restarting tui"
    assert app.exit_called is True
    assert disabled_file.exists() is False


def test_extensions_enable_reports_already_enabled(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()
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
        lambda _sources, known=None: Registry({"auth": manifest}),
    )

    message = runtime.commands.execute("/extension:enable", object(), ["auth"])

    assert message == "extension already enabled: auth"


def test_extensions_remove_requires_mode_choice(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    message = runtime.commands.execute("/extension:remove", object(), ["auth"])

    assert "choose removal mode" in message


def test_extensions_remove_keep_settings_removes_source_and_restarts(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources, known=None: Registry({"auth": manifest}),
    )

    runtime._write_extension_overrides("auth", {"client_id": "abc"})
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
    assert runtime._read_extension_overrides("auth") == {"client_id": "abc"}


def test_extensions_remove_purge_clears_overrides(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app

    source = f"local:{tmp_path / 'auth-ext'}"
    store = runtime._extensions_sources_file()
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources, known=None: Registry({"auth": manifest}),
    )

    runtime._write_extension_overrides("auth", {"client_id": "abc"})
    message = runtime.commands.execute(
        "/extension:remove",
        app,
        ["auth", "purge"],
    )

    assert message == "removed extension auth (purged settings); restarting tui"
    assert app.exit_called is True
    assert registry.has("auth") is False
    assert registry.remove_calls == ["auth"]
    assert runtime._read_extension_overrides("auth") == {}


def test_reload_requires_confirm_warning(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    message = runtime.commands.execute("/reload", object(), [])

    assert message.startswith("warning: /reload")


def test_reload_confirm_restarts_tui_immediately(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app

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
    app = ReloadApp()
    runtime._active_app = app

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
        assert runtime.reload_pending is True
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert runtime.reload_pending is False

    asyncio.run(_scenario())

    assert "reload:waiting" in app.runtime_centers
    assert "reload complete: added 1 extension(s); restarting tui" in app.footer_messages
    assert app.exit_called is True


def test_installer_path_walks_up_from_extension_root(tmp_path):
    checkout = tmp_path / "checkout"
    (checkout / "bin").mkdir(parents=True)
    installer = checkout / "bin" / "install.sh"
    installer.write_text("#!/bin/sh\n", encoding="utf-8")
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    runtime.set_extension_root(checkout / "extensions" / "brave_tui")
    assert runtime._installer_path() == installer

    runtime.set_extension_root(tmp_path / "elsewhere")
    assert runtime._installer_path() is None


def test_settings_change_reloads_immediately_when_idle(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: no new extensions found",
    )

    message = runtime._after_settings_change("auth", "flow", "saved")

    assert message == ("saved setting auth.flow; reload complete: no new extensions found; restarting tui")
    assert runtime._restart_requested is True


def test_settings_change_posts_reload_notification_after_workers_complete(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app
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
        message = runtime._after_settings_change("auth", "flow", "saved")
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

    staged = runtime._after_settings_change(
        "auth",
        "flow",
        "saved",
        defer_reload=True,
    )
    assert "reload check pending until settings popup closes" in staged
    assert runtime._restart_requested is False

    final = runtime.finalize_settings_changes()
    assert final == "settings changed; reload complete: no new extensions found; restarting tui"
    assert runtime._restart_requested is True


def test_finalize_settings_changes_queues_notification_when_workers_running(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    app = ReloadApp()
    runtime._active_app = app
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

    runtime._after_settings_change("auth", "flow", "saved", defer_reload=True)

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

    managed_dir = runtime._managed_extensions_root() / "local" / "dummy-extension"
    expected_source = f"local:{managed_dir}"

    assert message == (
        f"installed extension source: {expected_source}; reload complete: added 1 extension(s)"
    )
    assert (managed_dir / "extension.yaml").is_file()

    store = runtime._extensions_sources_file()
    assert expected_source in store.read_text(encoding="utf-8")


def test_extensions_install_does_not_register_name_before_load_succeeds(tmp_path, monkeypatch):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    source_dir = tmp_path / "dummy-extension"
    _write_test_extension(source_dir, name="dummy")

    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: loaded 0 extension(s), failed 1",
    )

    runtime.commands.execute("/extension:install", object(), [f"local:{source_dir}"])

    assert "dummy" not in runtime._extension_name_registry().names()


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

    managed_dir = runtime._managed_extensions_root() / "local" / "zipdemo"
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

    installed_wheels: list[Path] = []
    monkeypatch.setattr(
        ManagedExtensionVenv,
        "install_wheel",
        lambda _self, _name, path: installed_wheels.append(path),
    )
    monkeypatch.setattr(runtime.runtime_workers, "running_count", lambda: 0)
    monkeypatch.setattr(
        runtime,
        "_reload_extensions_now",
        lambda: "reload complete: added 1 extension(s)",
    )

    message = runtime.commands.execute("/extension:install", object(), [f"local:{wheel}"])

    managed_dir = runtime._managed_extensions_root() / "local" / "wheeldemo-1.0.0-py3-none-any"
    expected_source = f"local:{managed_dir}"

    assert message.startswith(f"installed extension source: {expected_source};")
    assert (managed_dir / "extension.yaml").is_file()
    assert installed_wheels == [wheel.resolve()]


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


def test_update_check_publishes_notifications_after_bind(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})

    action = type(
        "Action",
        (),
        {
            "text": "CLI update available",
            "action_command": "/updates:install cli --tag v1.2.0",
        },
    )()
    notifier = UpdateNotifierStub(actions=[action])
    runtime._update_notifier = notifier

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())

    runtime.bind_services(services)
    runtime._publish_update_notifications_once()

    assert notifier.extension_versions == {}
    items = runtime.notifications.list_items()
    assert len(items) == 1
    assert items[0]["source"] == "updates"
    assert items[0]["action_command"] == "/updates:install cli --tag v1.2.0"


def test_update_check_failure_does_not_stop_tui_run(tmp_path):
    class _TransportFailure(Exception):
        """Mirrors HttpError, which does not subclass OSError."""

    class _FailingNotifier(UpdateNotifierStub):
        def check(self, current_cli_version, extension_versions, http_client=None):
            raise _TransportFailure("SSL: CERTIFICATE_VERIFY_FAILED")

    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._update_notifier = _FailingNotifier()

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    runtime.bind_services(services)

    runtime._publish_update_notifications_once()

    assert runtime.notifications.list_items() == []


def test_runtime_bind_services_respects_general_update_repository_and_disable_flag(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._write_general_overrides(
        {
            "general.update.repository": "acme/custom-brave",
            "general.update.check.enabled": False,
            "general.update.check.interval_hours": 4,
        }
    )

    notifier = UpdateNotifierStub()
    runtime._update_notifier = notifier

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    runtime.bind_services(services)

    assert notifier.repository == ""
    assert notifier.check_called is False


def test_update_check_applies_general_update_repository(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path / "tui")})
    runtime._write_general_overrides(
        {
            "general.update.repository": "acme/custom-brave",
            "general.update.check.enabled": True,
            "general.update.check.interval_hours": 4,
        }
    )

    notifier = UpdateNotifierStub()
    runtime._update_notifier = notifier

    services = ServiceRegistry()
    services.add("engine.registry", ExtensionRegistry())
    runtime.bind_services(services)
    runtime._publish_update_notifications_once()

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

    assert runtime._master_login_timeout_seconds == 1200.0
    assert runtime._master_login_warn_before_seconds == 300.0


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
    app = ReloadApp()
    runtime._active_app = app

    managed_dir = runtime._managed_extensions_root() / "local" / "auth"
    _write_test_extension(managed_dir, name="auth")

    source = f"local:{managed_dir}"
    store = runtime._extensions_sources_file()
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(f"{source}\n", encoding="utf-8")

    manifest = ExtensionManifest(
        name="auth",
        description="Auth token provider",
        version="1.0",
        entry_point="auth_ext:AuthExtension",
    )
    registry = Registry({"auth": manifest})
    services = ServiceRegistry()
    services.add("engine.registry", registry)
    runtime.bind_services(services)

    monkeypatch.setattr(
        BootstrapCompositionRoot,
        "build_extension_registry",
        lambda _sources: Registry({"auth": manifest}),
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

    store = runtime._extensions_sources_file()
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
    runtime._maybe_load_recorded_sources_on_startup()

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

    store = runtime._extensions_sources_file()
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
    runtime._maybe_load_recorded_sources_on_startup()
    assert runtime.commands.exists("/startup:probe") is True

    app = ReloadApp()
    runtime._active_app = app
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

    ext.provide_services(Context(services))

    message = ext._runtime_service.runtime().unlock_master_key("anything")
    assert message == "master key accepted"
