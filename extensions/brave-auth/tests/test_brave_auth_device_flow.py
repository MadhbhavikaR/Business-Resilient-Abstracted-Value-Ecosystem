"""Tests for the msal-backed device code flow (fake msal via sys.modules)."""

import json
import sys
import time
from types import ModuleType

import pytest

from brave.core.secrets.secret_store import SecretStore
from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_device_flow import DeviceFlowClient
from brave_auth.brave_auth_record import TokenRecord
from brave_auth.brave_auth_ui_port import AuthUiPort
from doubles.extensions.brave_auth.always_pending import AlwaysPending
from doubles.extensions.brave_auth.fake_msal_app import FakeMsalApp
from doubles.extensions.brave_auth.no_code import NoCode
from doubles.extensions.brave_auth.recording_public_client_application import (
    RecordingPublicClientApplication,
)
from doubles.extensions.brave_auth.test_brave_auth_device_flow.browser_app_verification_uri import (
    BrowserAppVerificationUri,
)
from doubles.extensions.brave_auth.test_brave_auth_device_flow.browser_app_verification_uri_complete import (
    BrowserAppVerificationUriComplete,
)


def _headless_ui() -> AuthUiPort:
    return AuthUiPort(lambda: None)


KEY = b"auth-device-test-master-key"


CONFIG = {
    "client_id": "cid-1",
    "tenant_id": "tid-1",
    "scope": "openid profile email offline_access",
}


def _install_msal(monkeypatch, app: FakeMsalApp) -> None:
    def public_client_application(*_args, **_kwargs) -> FakeMsalApp:
        return app

    mod = ModuleType("msal")
    mod.PublicClientApplication = public_client_application
    monkeypatch.setitem(sys.modules, "msal", mod)


def test_initiate_flow_returns_msal_state_plus_app(monkeypatch):
    app = FakeMsalApp()
    _install_msal(monkeypatch, app)
    state = DeviceFlowClient(CONFIG).initiate_flow()

    assert state["app"] is app and state["user_code"] == "ABCD-1234"
    assert "code ABCD-1234" in str(state["message"])


def test_initiate_flow_filters_reserved_scopes_before_msal_call(monkeypatch):
    app = FakeMsalApp()
    _install_msal(monkeypatch, app)
    state = DeviceFlowClient(CONFIG).initiate_flow()

    assert state["app"] is app
    assert "openid" not in app.last_scopes
    assert "profile" not in app.last_scopes
    assert "offline_access" not in app.last_scopes
    assert "email" in app.last_scopes


def test_initiate_flow_opens_browser_when_verification_uri_present(monkeypatch):
    opened = {"url": None}

    def fake_open(url):
        opened["url"] = url
        return True

    monkeypatch.setattr("brave_auth.brave_auth_device_flow.webbrowser.open", fake_open)

    _install_msal(monkeypatch, BrowserAppVerificationUri())
    DeviceFlowClient(CONFIG).initiate_flow()

    assert opened["url"] == "https://example.com/device"


def test_initiate_flow_ignores_browser_open_failures(monkeypatch):
    def failing_open(_url):
        raise OSError("browser unavailable")

    monkeypatch.setattr("brave_auth.brave_auth_device_flow.webbrowser.open", failing_open)

    _install_msal(monkeypatch, BrowserAppVerificationUriComplete())
    state = DeviceFlowClient(CONFIG).initiate_flow()

    assert state["user_code"] == "ABCD-1234"


def test_coerce_bool_accepts_boolean_like_values():
    assert DeviceFlowClient._coerce_bool(True, default=False) is True
    assert DeviceFlowClient._coerce_bool(False, default=True) is False
    assert DeviceFlowClient._coerce_bool("yes", default=False) is True
    assert DeviceFlowClient._coerce_bool("off", default=True) is False
    assert DeviceFlowClient._coerce_bool(None, default=True) is True


def test_coerce_bool_rejects_invalid_values():
    with pytest.raises(ValueError, match="verify_ssl must be boolean-like"):
        DeviceFlowClient._coerce_bool("maybe", default=False)


def test_initiate_flow_requires_user_code(monkeypatch):
    _install_msal(monkeypatch, NoCode())

    with pytest.raises(ValueError, match="device code initiation failed: AADSTS14508"):
        DeviceFlowClient(CONFIG).initiate_flow()


def test_initiate_flow_default_disables_msal_tls_verify(monkeypatch):
    factory = RecordingPublicClientApplication()
    mod = ModuleType("msal")
    mod.PublicClientApplication = factory
    monkeypatch.setitem(sys.modules, "msal", mod)

    state = DeviceFlowClient(dict(CONFIG)).initiate_flow()

    app = factory.created[0]
    assert state["app"] is app
    assert app.verify is False


def test_initiate_flow_allows_verify_override(monkeypatch):
    factory = RecordingPublicClientApplication()
    mod = ModuleType("msal")
    mod.PublicClientApplication = factory
    monkeypatch.setitem(sys.modules, "msal", mod)

    cfg = dict(CONFIG)
    cfg["verify_ssl"] = True
    DeviceFlowClient(cfg).initiate_flow()

    app = factory.created[0]
    assert app.verify is True


def test_acquire_token_returns_full_success_result():
    app = FakeMsalApp()
    state = {"app": app}

    result = DeviceFlowClient(CONFIG).acquire_token(state)

    assert result["access_token"] == "dt-1" and result["expires_in"] == 3600
    assert result["refresh_token"] == "rf-x"


def test_acquire_token_polls_pending_then_succeeds():
    app = FakeMsalApp(
        results=[
            {
                "error": "authorization_pending",
                "error_description": "User action pending",
            }
        ]
    )

    result = DeviceFlowClient(CONFIG).acquire_token({"app": app})

    assert app.calls == 2 and result["access_token"] == "dt-1"


def test_acquire_token_raises_on_grant_error():
    app = FakeMsalApp(
        results=[
            {
                "error": "interaction_required",
                "error_description": "user must interact",
            }
        ]
    )

    with pytest.raises(ValueError, match="device code flow failed: user must interact"):
        DeviceFlowClient(CONFIG).acquire_token({"app": app})


def test_acquire_token_times_out_while_pending():
    with pytest.raises(TimeoutError, match="timed out"):
        DeviceFlowClient(CONFIG).acquire_token({"app": AlwaysPending()}, timeout=0.05)


def test_acquire_token_can_be_cancelled():
    with pytest.raises(InterruptedError, match="cancelled by user"):
        DeviceFlowClient(CONFIG).acquire_token(
            {"app": AlwaysPending()},
            timeout=5.0,
            is_cancelled=lambda: True,
        )


def test_auth_client_persists_device_code_grant(tmp_path, monkeypatch):
    factory = RecordingPublicClientApplication()
    mod = ModuleType("msal")
    mod.PublicClientApplication = factory
    monkeypatch.setitem(sys.modules, "msal", mod)

    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    section = {"providers": {"m": dict(CONFIG)}}
    client = OAuthClient(object(), store, section, ui=_headless_ui())

    token = client.get_access_token("m")

    app = factory.created[0]
    assert token == "dt-1" and app.calls >= 1
    assert app.client_id == "cid-1" and str(app.authority).endswith("/tid-1")
    assert app.verify is False
    record = TokenRecord.from_json(json.loads(store.get("auth.m.token")))
    assert record.access_token == "dt-1" and record.refresh_token == "rf-x"
    assert time.time() + 3500 < record.expires_at <= time.time() + 3700


def test_auth_client_device_flow_requires_tenant_and_scope(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)

    with pytest.raises(ValueError, match="tenant_id"):
        client = OAuthClient(
            object(),
            store,
            {"providers": {"m": {"client_id": "c", "scope": "openid"}}},
            ui=_headless_ui(),
        )
        client.get_access_token("m")

    with pytest.raises(ValueError, match="scope"):
        client = OAuthClient(
            object(),
            store,
            {"providers": {"m": {"client_id": "c", "tenant_id": "t"}}},
            ui=_headless_ui(),
        )
        client.get_access_token("m")


def test_unknown_flow_rejected(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)

    with pytest.raises(ValueError, match="unknown 'flow'"):
        client = OAuthClient(
            object(),
            store,
            {
                "providers": {
                    "m": {
                        "client_id": "c",
                        "tenant_id": "t",
                        "scope": "s",
                        "flow": "password",
                    }
                }
            },
            ui=_headless_ui(),
        )
        client.get_access_token("m")
