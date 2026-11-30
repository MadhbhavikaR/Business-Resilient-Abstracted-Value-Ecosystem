"""Extension-level tests for brave-proxy: capability wiring, CLI commands, and TUI commands."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from brave_core_sdk import ExtensionNameRegistry
from brave_proxy.brave_proxy_ext import BraveProxyExtension
from brave_proxy.brave_proxy_lists import BraveProxyLists
from doubles.extensions.brave_proxy.fake_auth_service import FakeAuthService
from doubles.extensions.brave_proxy.fake_tui_runtime import FakeTuiRuntime
from doubles.extensions.brave_proxy.fake_tui_sdk import FakeTuiSdk


@pytest.fixture(autouse=True)
def _brave_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the lists file in a temp BRAVE_HOME and whitelist the test caller."""
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path))
    lists = BraveProxyLists(tmp_path / "brave-proxy" / "extension-lists.json")
    ExtensionNameRegistry(tmp_path / "extension-names.json").add("tester")
    lists.reconcile(("tester",))
    lists.move("tester", "whitelist")


def _bind(services: dict[str, object], config: dict[str, object] | None = None) -> BraveProxyExtension:
    extension = BraveProxyExtension()
    extension.on_initialize(config or {})
    extension.provide_services(SimpleNamespace(services=services))
    return extension


def _cli(extension: BraveProxyExtension, name: str):
    return next(command for command in extension.cli_commands({}) if command.name == name)


def test_provide_services_publishes_both_capabilities() -> None:
    extension = BraveProxyExtension()
    extension.on_initialize({})
    published = extension.provide_services(SimpleNamespace(services={"auth": FakeAuthService()}))

    assert set(published) == {"proxy.preflight", "proxy.env"}
    result = published["proxy.env"]({"proxy_url": "http://p:1", "extension": "tester"})
    assert result["env"]["HTTP_PROXY"] == "http://p:1"


def test_cli_preflight_raises_when_probe_fails() -> None:
    extension = _bind({"auth": FakeAuthService(ok=False, status=403)})

    with pytest.raises(RuntimeError, match="preflight failed for 'corp'.*HTTP 403"):
        _cli(extension, "proxy:preflight").invoke({"provider": "corp", "extension": "tester"})


def test_cli_env_uses_settings_when_flags_are_absent() -> None:
    extension = _bind({}, {"proxy_url": "http://settings:8080"})
    result = _cli(extension, "proxy:env").invoke({"extension": "tester"})

    assert "HTTP_PROXY=http://settings:8080" in result.text


def test_tui_commands_register_when_tui_sdk_is_present() -> None:
    sdk = FakeTuiSdk()
    _bind({"auth": FakeAuthService(), "tui.sdk": sdk})

    assert set(sdk.commands.registered) == {"/proxy:preflight", "/proxy:env", "/proxy:settings"}


def test_tui_form_offers_provider_dropdown_and_purpose_default() -> None:
    sdk = FakeTuiSdk()
    _bind({"auth": FakeAuthService(providers=("corp", "partner")), "tui.sdk": sdk})
    sdk.commands.registered["/proxy:preflight"]["handler"](None, [])

    schema = sdk.runtime.popups[0]["schema"]
    provider = schema["fields"][1]
    assert schema["fields"][0]["name"] == "extension"
    assert [option["value"] for option in provider["options"]] == ["corp", "partner"]
    assert schema["fields"][3]["value"] == "external"


def test_tui_blank_provider_shows_error_in_panel() -> None:
    sdk = FakeTuiSdk()
    _bind({"auth": FakeAuthService(), "tui.sdk": sdk})
    sdk.commands.registered["/proxy:preflight"]["handler"](None, [])
    on_done = sdk.runtime.popups[0]["on_done"]
    on_done({"extension": "tester", "provider": "", "probe_target": "/", "purpose": "external"})

    title, text = sdk.runtime.panels[-1]
    assert title == "Proxy preflight"
    assert "needs a provider name" in text


def test_tui_falls_back_to_cli_hint_when_popup_is_unavailable() -> None:
    runtime = FakeTuiRuntime(popup_error=RuntimeError("no TUI host"))
    sdk = FakeTuiSdk(runtime)
    _bind({"auth": FakeAuthService(), "tui.sdk": sdk})
    sdk.commands.registered["/proxy:preflight"]["handler"](None, [])

    _title, text = runtime.panels[-1]
    assert "proxy:preflight" in text
