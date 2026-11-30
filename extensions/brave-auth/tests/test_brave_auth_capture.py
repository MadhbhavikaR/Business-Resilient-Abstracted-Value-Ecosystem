"""Tests for browser bearer-token capture in the auth extension (no Edge is launched)."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path

import pytest

from brave_auth.brave_auth_capture_browser import AuthCaptureBrowser
from brave_auth.brave_auth_capture_consent import AuthCaptureConsent
from brave_auth.brave_auth_capture_settings import AuthCaptureSettings
from brave_auth.brave_auth_capture_token_filter import AuthCaptureTokenFilter
from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_record import TokenRecord
from brave_auth.brave_auth_ui_port import AuthUiPort
from brave.core.secrets.secret_store import SecretStore
from brave_http_client.brave_http_client_http_client import HttpClient

KEY = b"auth-capture-test-master-key"
ORIGIN = "https://backstage.example.test"
PATH = "/api/catalog/"
CONFIG = {"auth_type": "capture", "origin": ORIGIN, "path_prefix": PATH}


def _jwt(exp: float) -> str:
    def part(data: dict) -> str:
        raw = json.dumps(data).encode()
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")

    return f"{part({'alg': 'none'})}.{part({'exp': exp})}.sig"


def _filter(settings_extra: dict | None = None) -> AuthCaptureTokenFilter:
    settings = AuthCaptureSettings.from_config("capture", {**CONFIG, **(settings_extra or {})})
    return AuthCaptureTokenFilter(settings)


def test_filter_accepts_bearer_on_matching_origin_and_path() -> None:
    now = time.time()
    token = _jwt(now + 3600)

    record = _filter().accept(f"{ORIGIN}{PATH}items", f"Bearer {token}", now)

    assert record is not None
    assert record.access_token == token


@pytest.mark.parametrize(
    ("url", "authorization"),
    [
        ("https://other.example.test/api/catalog/items", "Bearer x"),
        (f"{ORIGIN}/api/other/items", "Bearer x"),
        (f"{ORIGIN}{PATH}items", "Basic abc"),
    ],
)
def test_filter_rejects_other_origin_path_or_scheme(url: str, authorization: str) -> None:
    assert _filter().accept(url, authorization, time.time()) is None


def test_filter_rejects_token_expiring_within_thirty_seconds() -> None:
    now = time.time()

    assert _filter().accept(f"{ORIGIN}{PATH}x", f"Bearer {_jwt(now + 10)}", now) is None


def test_settings_reject_non_https_origin_with_fix() -> None:
    with pytest.raises(ValueError, match="fix:"):
        AuthCaptureSettings.from_config("capture", {**CONFIG, "origin": "http://backstage.example.test"})


def test_settings_require_origin_with_fix() -> None:
    with pytest.raises(ValueError, match="fix:"):
        AuthCaptureSettings.from_config("capture", {"auth_type": "capture"})


def test_any_site_without_path_prefix_accepts_bearer_on_any_path() -> None:
    now = time.time()
    token = _jwt(now + 3600)
    filter_ = AuthCaptureTokenFilter(
        AuthCaptureSettings.from_config(
            "portal", {"auth_type": "capture", "origin": "https://portal.example.test"}
        )
    )

    assert filter_.accept("https://portal.example.test/any/where", f"Bearer {token}", now) is not None
    assert filter_.accept("https://other.example.test/any/where", f"Bearer {token}", now) is None


def test_provider_without_origin_is_rejected_when_added(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="fix:"):
        OAuthClient(
            HttpClient(base_url="", timeout=5),
            SecretStore(path=tmp_path / "secrets.enc", master_key=KEY),
            {
                "providers": {"capture": {"auth_type": "capture"}},
                "origin_policy": {"allowed_origins": [ORIGIN]},
            },
            ui=AuthUiPort(lambda: None),
        )


def test_empty_allowlist_rejects_provider_when_added(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="origin_policy.allowed_origins"):
        OAuthClient(
            HttpClient(base_url="", timeout=5),
            SecretStore(path=tmp_path / "secrets.enc", master_key=KEY),
            {"providers": {"capture": CONFIG}},
            ui=AuthUiPort(lambda: None),
        )


def test_allowlist_rejects_origin_not_listed_when_added(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="origin_policy.allowed_origins"):
        OAuthClient(
            HttpClient(base_url="", timeout=5),
            SecretStore(path=tmp_path / "secrets.enc", master_key=KEY),
            {
                "providers": {"capture": CONFIG},
                "origin_policy": {"allowed_origins": ["https://other.example.test"]},
            },
            ui=AuthUiPort(lambda: None),
        )


def test_allowlist_accepts_listed_origin_when_added(tmp_path: Path) -> None:
    OAuthClient(
        HttpClient(base_url="", timeout=5),
        SecretStore(path=tmp_path / "secrets.enc", master_key=KEY),
        {"providers": {"capture": CONFIG}, "origin_policy": {"allowed_origins": [ORIGIN]}},
        ui=AuthUiPort(lambda: None),
    )


def _client(
    tmp_path, monkeypatch, consent: bool, capture_calls: list[str]
) -> tuple[OAuthClient, SecretStore]:
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    section = {"providers": {"capture": CONFIG}, "origin_policy": {"allowed_origins": [ORIGIN]}}
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section, ui=AuthUiPort(lambda: None))

    monkeypatch.setattr(AuthCaptureConsent, "confirm", lambda self, provider, origin: consent)

    def fake_capture(self: AuthCaptureBrowser) -> TokenRecord:
        capture_calls.append(self._settings.provider)
        return TokenRecord(access_token=_jwt(time.time() + 3600), expires_at=time.time() + 3600)

    monkeypatch.setattr(AuthCaptureBrowser, "capture", fake_capture)
    return client, store


def test_declined_consent_raises_and_never_starts_browser(tmp_path, monkeypatch) -> None:
    calls: list[str] = []
    client, _ = _client(tmp_path, monkeypatch, consent=False, capture_calls=calls)

    with pytest.raises(ValueError, match="declined"):
        client.get_access_token("capture")

    assert calls == []


def test_granted_consent_captures_stores_and_returns_token(tmp_path, monkeypatch) -> None:
    calls: list[str] = []
    client, store = _client(tmp_path, monkeypatch, consent=True, capture_calls=calls)

    token = client.get_access_token("capture")

    assert calls == ["capture"]
    assert token.count(".") == 2
    stored = json.loads(store.get("auth.capture.token"))
    assert stored["access_token"] == token


def test_stored_unexpired_token_is_reused_without_consent(tmp_path, monkeypatch) -> None:
    calls: list[str] = []
    client, store = _client(tmp_path, monkeypatch, consent=False, capture_calls=calls)
    stored_token = _jwt(time.time() + 3600)
    record = TokenRecord(access_token=stored_token, expires_at=time.time() + 3600)
    store.set("auth.capture.token", json.dumps(record.as_json()))

    assert client.get_access_token("capture") == stored_token
    assert calls == []


def test_captured_token_is_never_logged(tmp_path, monkeypatch, caplog, capsys) -> None:
    calls: list[str] = []
    client, _ = _client(tmp_path, monkeypatch, consent=True, capture_calls=calls)

    with caplog.at_level("DEBUG"):
        token = client.get_access_token("capture")

    captured = capsys.readouterr()
    assert token not in captured.out + captured.err
    assert token not in caplog.text
