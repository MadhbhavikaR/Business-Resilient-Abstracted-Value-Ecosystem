"""Tests for brave-marketplace argument parsing and service workflows."""

from __future__ import annotations

import hashlib
import hmac
from importlib.resources import files
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse
from urllib.request import url2pathname

import pytest

from brave_marketplace.brave_marketplace_arg_parser import parse_name_value_arguments
from brave_marketplace.brave_marketplace_cli_commands import MarketplaceCliCommands
from brave_marketplace.brave_marketplace_ext import BraveMarketplaceExtension
from brave_marketplace_services.brave_marketplace_service import MarketplaceService

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]


def _signed_catalog_text(document: dict[str, object]) -> str:
    banner_key = hashlib.sha256(files("brave").joinpath("banner").read_bytes()).hexdigest()
    message = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
    signature = hmac.new(banner_key.encode("ascii"), message, hashlib.sha256).hexdigest()
    return json.dumps({**document, "signature": {"algorithm": "HMAC-SHA256", "value": signature}})


_AUTH_CATALOG: dict[str, object] = {
    "schema_version": "1.2",
    "epoch": 1,
    "extensions": [
        {
            "name": "auth",
            "description": "Auth extension",
            "version": "0.1.0",
            "source": "pypi:brave-extension-auth==0.1.0",
            "dependencies": ["http-client==0.1.0"],
        }
    ],
}


def test_parse_name_value_arguments_accepts_list_tokens() -> None:
    parsed = parse_name_value_arguments(
        ["name=auth", "refresh=true"],
        ("name", "refresh"),
    )

    assert parsed == {"name": "auth", "refresh": "true"}


def test_parse_name_value_arguments_rejects_unknown_input() -> None:
    with pytest.raises(ValueError, match="unknown input 'invalid'"):
        parse_name_value_arguments(["invalid=value"], ("name",))


def test_parse_name_value_arguments_rejects_repeated_name() -> None:
    with pytest.raises(ValueError, match="is repeated"):
        parse_name_value_arguments(["name=auth", "name=http-client"], ("name",))


def test_parse_name_value_arguments_rejects_unclosed_quotes() -> None:
    with pytest.raises(ValueError, match="close quotes"):
        parse_name_value_arguments("name='auth", ("name",))


def test_service_resolve_bool_precedence() -> None:
    service = MarketplaceService()
    service.on_initialize(
        {
            "catalog_sources": {},
            "command_defaults": {
                "list": {
                    "refresh": "true",
                }
            },
        }
    )

    assert (
        service.resolve_bool(
            key="list.refresh",
            command_value="false",
            cli_value="true",
        )
        is False
    )
    assert (
        service.resolve_bool(
            key="list.refresh",
            command_value=None,
            cli_value="false",
        )
        is False
    )
    assert (
        service.resolve_bool(
            key="list.refresh",
            command_value=None,
            cli_value=None,
        )
        is True
    )


def test_cli_defaults_and_choices_match_service_contract() -> None:
    service = MarketplaceService()
    service.on_initialize({"catalog_sources": {}})
    commands = {command.name: command for command in MarketplaceCliCommands(service).commands()}

    list_refresh = next(
        parameter for parameter in commands["marketplace:list"].parameters if parameter.name == "refresh"
    )
    assert list_refresh.default == service.cli_default("list.refresh")
    assert list_refresh.choices == service.bool_values()

    pull_install = next(
        parameter for parameter in commands["marketplace:pull"].parameters if parameter.name == "install"
    )
    assert pull_install.default == service.cli_default("pull.install")
    assert pull_install.choices == service.bool_values()

    uninstall_mode = next(
        parameter for parameter in commands["marketplace:uninstall"].parameters if parameter.name == "mode"
    )
    assert uninstall_mode.default == service.cli_default("uninstall.mode")
    assert uninstall_mode.choices == service.uninstall_modes()


class _FileHttpClient:
    """Serve ``file://`` catalog URLs from disk in place of the http.client service."""

    def request(self, method: str, url: str, *, caller: str, headers: dict[str, str]) -> SimpleNamespace:
        del method, caller, headers
        path = url2pathname(urlparse(url).path)
        return SimpleNamespace(ok=True, status=200, content=Path(path).read_bytes())


def _service_for_catalog(tmp_path: Path, catalog_text: str) -> MarketplaceService:
    source_catalog = tmp_path / "marketplace.json"
    source_catalog.write_text(catalog_text, encoding="utf-8")
    service = MarketplaceService()
    service.on_initialize(
        {
            "catalog_sources": {
                "official": {
                    "url": source_catalog.resolve().as_uri(),
                    "auth_provider": "",
                    "auth_env": "",
                }
            },
            "catalog_cache_ttl_seconds": 900,
        }
    )
    service._http_client = _FileHttpClient()
    return service


def test_service_pull_install_uninstall_headless(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))

    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))

    pulled = service.pull_catalog(force=True)
    assert len(pulled["extensions"]) == 1

    installed = service.install_extension("auth", refresh=False, app=None)
    assert installed["name"] == "auth"

    sources_file = home / "extensions.sources"
    assert "pypi:brave-extension-auth==0.1.0" in sources_file.read_text(encoding="utf-8")

    config_path = home / "config.yaml"
    config_path.write_text("extensions:\n  auth:\n    provider: github\n", encoding="utf-8")
    uninstalled = service.uninstall_extension("auth", mode="purge", app=None)
    assert uninstalled["mode"] == "purge"

    assert not sources_file.exists()
    assert "auth:" not in config_path.read_text(encoding="utf-8")


def test_service_pulls_local_catalog_from_install_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    catalog_dir = tmp_path / "catalogs"
    catalog_dir.mkdir()
    (catalog_dir / "auth-0.1.0-py3-none-any.whl").write_bytes(b"wheel")
    row = {**_AUTH_CATALOG["extensions"][0], "artifact_url": "auth-0.1.0-py3-none-any.whl"}
    catalog_path = catalog_dir / "brave-marketplace.json"
    catalog_path.write_text(_signed_catalog_text({**_AUTH_CATALOG, "extensions": [row]}), encoding="utf-8")
    (home / "install-profile.json").write_text(
        json.dumps({"catalogs": [{"path": str(catalog_path), "kind": "extensions"}]}), encoding="utf-8"
    )
    service = MarketplaceService()
    service.on_initialize(
        {
            "catalog_sources": {},
            "catalog_cache_ttl_seconds": 900,
            "catalog_cache_file": str(home / "catalog-cache.json"),
            "download_directory": str(home / "downloads"),
            "installed_registry_file": str(home / "installed.json"),
        }
    )

    pulled = service.pull_catalog(force=True)
    assert [entry["name"] for entry in pulled["extensions"]] == ["auth"]

    service.install_extension("auth", refresh=False, app=None)
    downloaded = (home / "downloads" / "auth" / "0.1.0" / "auth-0.1.0-py3-none-any.whl").resolve()
    assert f"local:{downloaded}" in (home / "extensions.sources").read_text(encoding="utf-8")


def test_service_merges_catalogs_newest_epoch_wins_and_lists_versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    older = tmp_path / "older.json"
    newer = tmp_path / "newer.json"
    auth_row = _AUTH_CATALOG["extensions"][0]
    older.write_text(
        _signed_catalog_text(
            {
                "epoch": 1,
                "extensions": [
                    {**auth_row, "description": "old text"},
                    {**auth_row, "version": "0.2.0", "description": "v2 text"},
                ],
            }
        ),
        encoding="utf-8",
    )
    newer.write_text(
        _signed_catalog_text({"epoch": 2, "extensions": [{**auth_row, "description": "new text"}]}),
        encoding="utf-8",
    )
    (home / "install-profile.json").write_text(
        json.dumps(
            {
                "catalogs": [
                    {"path": str(older), "kind": "extensions"},
                    {"path": str(newer), "kind": "extensions"},
                ]
            }
        ),
        encoding="utf-8",
    )
    service = MarketplaceService()
    service.on_initialize(
        {
            "catalog_sources": {},
            "catalog_cache_ttl_seconds": 900,
            "catalog_cache_file": str(home / "catalog-cache.json"),
            "download_directory": str(home / "downloads"),
            "installed_registry_file": str(home / "installed.json"),
        }
    )

    rows = service.pull_catalog(force=True)["extensions"]

    assert [(row["version"], row["description"]) for row in rows] == [
        ("0.1.0", "new text"),
        ("0.2.0", "v2 text"),
    ]
    assert service._catalog_entry("auth", refresh=False, version="0.2.0")["version"] == "0.2.0"
    with pytest.raises(ValueError, match="version '9.9.9'"):
        service._catalog_entry("auth", refresh=False, version="9.9.9")


def test_service_tui_install_records_only_when_extension_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))
    service.pull_catalog(force=True)

    def run_without_load(command: str, clear_after: bool) -> None:
        return None

    with pytest.raises(RuntimeError, match="did not load"):
        service.install_extension(
            "auth",
            refresh=False,
            app=SimpleNamespace(execute_command=run_without_load, reload_pending=lambda: False),
        )
    assert service._read_installed_registry() == {}

    def run_with_load(command: str, clear_after: bool) -> None:
        (home / "extension-names.json").write_text(json.dumps({"installed": ["auth"]}), encoding="utf-8")

    result = service.install_extension(
        "auth", refresh=False, app=SimpleNamespace(execute_command=run_with_load)
    )
    assert result["action"] == "installed-in-tui"
    assert "auth" in service._read_installed_registry()


def test_service_empty_source_result_keeps_the_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))
    service.pull_catalog(force=True)
    cache_path = service._catalog_cache_file()
    cache_before = cache_path.read_text(encoding="utf-8")

    (tmp_path / "marketplace.json").write_text(
        _signed_catalog_text({"schema_version": "1.2", "epoch": 2, "extensions": []}),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="fix:"):
        service.pull_catalog(source="official", force=True)
    assert cache_path.read_text(encoding="utf-8") == cache_before


def test_service_install_reports_pending_when_reload_is_queued(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))
    service.pull_catalog(force=True)

    def run_queued(command: str, clear_after: bool) -> str:
        return "installed extension source: auth; reload queued: waiting for 1 active worker(s)"

    result = service.install_extension(
        "auth", refresh=False, app=SimpleNamespace(execute_command=run_queued, reload_pending=lambda: True)
    )
    assert result["action"] == "reload-pending"
    assert "auth" in service._read_installed_registry()


def test_service_install_fails_when_app_cannot_report_reload_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))
    service.pull_catalog(force=True)

    def run_queued(command: str, clear_after: bool) -> str:
        return "installed extension source: auth; reload queued: waiting for 1 active worker(s)"

    with pytest.raises(RuntimeError, match="fix:"):
        service.install_extension("auth", refresh=False, app=SimpleNamespace(execute_command=run_queued))


def test_service_default_paths_follow_brave_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = MarketplaceService()
    service.on_initialize({"catalog_sources": {}, "catalog_cache_ttl_seconds": 900})

    assert service._catalog_cache_file() == home / "marketplace" / "catalog-cache.json"
    assert service._download_directory() == home / "marketplace" / "downloads"
    assert service._installed_registry_file() == home / "marketplace" / "installed.json"


def test_service_rejects_unsigned_catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, json.dumps(_AUTH_CATALOG))

    with pytest.raises(RuntimeError, match="has no signature"):
        service.pull_catalog(force=True)


def test_service_rejects_tampered_catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    tampered = json.loads(_signed_catalog_text(_AUTH_CATALOG))
    tampered["extensions"][0]["source"] = "pypi:brave-extension-evil==6.6.6"
    service = _service_for_catalog(tmp_path, json.dumps(tampered))

    with pytest.raises(RuntimeError, match="failed the signature check"):
        service.pull_catalog(force=True)


def test_service_skips_framework_source_on_pull(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = _service_for_catalog(tmp_path, _signed_catalog_text(_AUTH_CATALOG))
    service.on_initialize(
        {
            "catalog_sources": {
                "official": {"url": (tmp_path / "marketplace.json").resolve().as_uri(), "kind": "extensions"},
                "framework": {
                    "url": (tmp_path / "missing-framework.json").resolve().as_uri(),
                    "kind": "framework",
                },
            },
        }
    )
    service._http_client = _FileHttpClient()

    pulled = service.pull_catalog(force=True)

    assert [source["name"] for source in pulled["sources"]] == ["official"]


def test_service_rejects_unknown_source_kind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))
    service = MarketplaceService()
    with pytest.raises(ValueError, match="invalid kind 'plugins'"):
        service.on_initialize(
            {"catalog_sources": {"bad": {"url": "https://example.test/x.json", "kind": "plugins"}}}
        )


def test_service_uninstall_requires_tracked_extension(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))

    service = MarketplaceService()
    service.on_initialize({"catalog_sources": {}})

    with pytest.raises(ValueError, match="not tracked"):
        service.uninstall_extension("auth", mode="keep-settings", app=None)


def test_extension_list_without_args_opens_form() -> None:
    extension = BraveMarketplaceExtension()
    extension.on_initialize({"catalog_sources": {}})

    forms: list[dict[str, object]] = []
    runtime = SimpleNamespace(
        register_completion_provider=lambda _provider: None,
        open_input_form_popup=lambda schema, on_done: forms.append({"schema": schema, "on_done": on_done}),
        show_bottom_panel=lambda _title, _text: None,
    )
    sdk = SimpleNamespace(
        runtime=runtime,
        commands=SimpleNamespace(register=lambda *_args, **_kwargs: None),
    )
    extension.provide_services(SimpleNamespace(services={"tui.sdk": sdk}, root=_EXTENSION_ROOT))
    message = extension._handle_list(SimpleNamespace(), [])

    assert message == "opened marketplace list form"
    assert len(forms) == 1
    assert forms[0]["schema"]["title"] == "Marketplace list"


def test_extension_list_form_opens_catalog_table(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path))
    extension = BraveMarketplaceExtension()
    extension.on_initialize({"catalog_sources": {}})

    forms: list[dict[str, object]] = []
    screens: list[dict[str, object]] = []
    closed: list[str] = []
    runtime = SimpleNamespace(
        register_completion_provider=lambda _provider: None,
        open_input_form_popup=lambda schema, on_done: forms.append({"schema": schema, "on_done": on_done}),
        open_workspace_screen=lambda **kwargs: screens.append(kwargs),
        close_workspace_screen=lambda screen_id: closed.append(screen_id),
        show_bottom_panel=lambda _title, _text: None,
    )
    sdk = SimpleNamespace(
        runtime=runtime,
        commands=SimpleNamespace(register=lambda *_args, **_kwargs: None),
    )
    extension.provide_services(SimpleNamespace(services={"tui.sdk": sdk}, root=_EXTENSION_ROOT))
    monkeypatch.setattr(
        extension._service,
        "list_extensions",
        lambda source=None, refresh=False: [{"name": "auth", "version": "0.1.0", "description": "Auth"}],
    )
    monkeypatch.setattr(extension._service, "loaded_extension_names", lambda: frozenset())
    installed: list[str] = []
    monkeypatch.setattr(
        extension._service,
        "install_extension",
        lambda name, refresh, app, version=None: (
            installed.append(name) or {"name": name, "install_source": "local:x"}
        ),
    )

    extension._handle_list(SimpleNamespace(), [])
    forms[0]["on_done"]({"source": "", "refresh": False})

    assert len(forms) == 1
    assert len(screens) == 1
    markup = (tmp_path / "marketplace" / "brave_marketplace_catalog.bsml").read_text(encoding="utf-8")
    assert '<button id="toggle-0" class="brave-marketplace-col-status">Install</button>' in markup
    screens[0]["on_event"]("toggle-0", {"event": "click"})
    assert installed == ["auth"]
    assert closed == ["brave-marketplace-catalog"]
    assert len(screens) == 2

    extension = BraveMarketplaceExtension()
    extension.on_initialize({"catalog_sources": {}})

    forms: list[dict[str, object]] = []
    runtime = SimpleNamespace(
        register_completion_provider=lambda _provider: None,
        open_input_form_popup=lambda schema, on_done: forms.append({"schema": schema, "on_done": on_done}),
        show_bottom_panel=lambda _title, _text: None,
    )
    sdk = SimpleNamespace(
        runtime=runtime,
        commands=SimpleNamespace(register=lambda *_args, **_kwargs: None),
    )
    extension.provide_services(SimpleNamespace(services={"tui.sdk": sdk}, root=_EXTENSION_ROOT))
    message = extension._handle_install(SimpleNamespace(), ["bad-token"])

    assert "invalid token 'bad-token'" in message
    assert forms == []


def test_capability_calls_use_shared_validation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("BRAVE_HOME", str(home))

    source_catalog = tmp_path / "marketplace.json"
    source_catalog.write_text(
        _signed_catalog_text(
            {
                "schema_version": "1.0",
                "epoch": 1,
                "extensions": [
                    {
                        "name": "auth",
                        "description": "Auth extension",
                        "version": "0.1.0",
                        "source": "pypi:brave-extension-auth==0.1.0",
                        "dependencies": ["http-client==0.1.0"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    extension = BraveMarketplaceExtension()
    extension.on_initialize(
        {
            "catalog_sources": {
                "official": {
                    "url": source_catalog.resolve().as_uri(),
                    "auth_provider": "",
                    "auth_env": "",
                }
            }
        }
    )
    extension.provide_services(SimpleNamespace(services={"http.client": _FileHttpClient()}))

    pulled = extension._capability_pull({})
    assert pulled["count"] == 1

    installed = extension._capability_install({"name": "auth"})
    assert installed["name"] == "auth"

    uninstalled = extension._capability_uninstall({"name": "auth", "mode": "purge"})
    assert uninstalled["mode"] == "purge"


def test_capability_install_requires_name_with_fix_line() -> None:
    extension = BraveMarketplaceExtension()
    extension.on_initialize({"catalog_sources": {}})

    with pytest.raises(ValueError, match="missing input 'name'.*fix:"):
        extension._capability_install({})
