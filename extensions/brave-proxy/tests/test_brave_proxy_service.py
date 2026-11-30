"""Service-level tests for brave-proxy: payload, preflight, env policy, and settings."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from brave_proxy.brave_proxy_lists import BraveProxyLists
from brave_proxy.brave_proxy_payload import BraveProxyPayload
from brave_proxy.brave_proxy_service import BraveProxyService
from brave_proxy.brave_proxy_settings import BraveProxySettings
from doubles.extensions.brave_proxy.fake_auth_service import FakeAuthService

EXTENSION_DIR = Path(__file__).resolve().parents[3] / "extensions" / "brave-proxy"
CALLER = {"extension": "tester"}


def _service(
    tmp_path: Path,
    auth: FakeAuthService | None = None,
    whitelisted: bool = True,
    **settings: str,
) -> BraveProxyService:
    lists = BraveProxyLists(tmp_path / "extension-lists.json")
    lists.reconcile(("tester",))
    if whitelisted:
        lists.move("tester", "whitelist")
    return BraveProxyService(BraveProxySettings(**settings), auth, lists)


def test_preflight_probes_root_when_no_target_is_given(tmp_path: Path) -> None:
    auth = FakeAuthService()
    result = _service(tmp_path, auth).preflight({"provider": "corp", **CALLER})

    assert auth.requests == [("corp", "GET", "/")]
    assert result["ok"] is True
    assert result["status"] == 200
    assert result["purpose"] == "external"
    assert result["proxied"] is True


def test_preflight_reports_failure_with_fix_line(tmp_path: Path) -> None:
    auth = FakeAuthService(ok=False, status=401)
    result = _service(tmp_path, auth).preflight({"provider": "corp", "purpose": "mcp", **CALLER})

    assert result["ok"] is False
    assert result["status"] == 401
    assert result["purpose"] == "mcp"
    assert "auth:status" in str(result["fix"])


def test_preflight_rejects_unknown_provider_and_lists_valid_names(tmp_path: Path) -> None:
    service = _service(tmp_path, FakeAuthService(providers=("corp",)))

    with pytest.raises(ValueError, match="'other' is not configured.*corp"):
        service.preflight({"provider": "other", **CALLER})


def test_preflight_without_auth_service_raises_runtime_error_with_fix(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="auth service is not bound.*fix:"):
        _service(tmp_path, None).preflight({"provider": "corp", **CALLER})


def test_calls_without_extension_name_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="needs an extension name"):
        _service(tmp_path).env({"proxy_url": "http://p:1"})


def test_payload_rejects_unknown_key() -> None:
    with pytest.raises(ValueError, match="unknown keys \\['token'\\]"):
        BraveProxyPayload.from_mapping({"token": "x"})


def test_payload_rejects_unknown_purpose() -> None:
    with pytest.raises(ValueError, match="purpose 'batch' is not valid"):
        BraveProxyPayload.from_mapping({"purpose": "batch"})


def test_payload_treats_empty_and_none_values_as_absent() -> None:
    payload = BraveProxyPayload.from_mapping({"provider": "", "probe_target": None})

    assert payload == BraveProxyPayload()


def test_env_uses_cli_value_before_settings_value(tmp_path: Path) -> None:
    service = _service(tmp_path, proxy_url="http://settings:8080", no_proxy="settings.local")
    result = service.env({"proxy_url": "http://cli:3128", **CALLER})

    assert result["env"] == {
        "HTTP_PROXY": "http://cli:3128",
        "HTTPS_PROXY": "http://cli:3128",
        "ALL_PROXY": "http://cli:3128",
        "NO_PROXY": "settings.local",
    }
    assert result["purpose"] == "external"
    assert result["proxied"] is True


def test_blacklisted_extension_gets_no_proxy_environment(tmp_path: Path) -> None:
    result = _service(tmp_path, whitelisted=False, proxy_url="http://settings:8080").env(CALLER)

    assert result["env"] == {}
    assert result["proxied"] is False


def test_env_without_any_proxy_url_raises_with_fix(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no proxy URL.*fix:"):
        _service(tmp_path).env(CALLER)


@pytest.mark.parametrize("url", ["ftp://proxy:21", "proxy:8080"])
def test_env_rejects_disallowed_scheme(tmp_path: Path, url: str) -> None:
    with pytest.raises(ValueError, match="scheme .* is not allowed"):
        _service(tmp_path).env({"proxy_url": url, **CALLER})


def test_settings_reject_non_text_value() -> None:
    with pytest.raises(ValueError, match="'proxy_url' must be text"):
        BraveProxySettings.from_config({"proxy_url": 8080})


def test_config_defaults_match_settings_defaults() -> None:
    config = yaml.safe_load((EXTENSION_DIR / "config.yaml").read_text(encoding="utf-8"))

    assert config["proxy_url"] == BraveProxySettings.DEFAULT_PROXY_URL
    assert config["no_proxy"] == BraveProxySettings.DEFAULT_NO_PROXY
