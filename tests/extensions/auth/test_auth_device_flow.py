"""Tests for the msal-backed device code flow (fake msal via sys.modules)."""

import json
import sys
import time
from types import ModuleType

import pytest

from brave.core.secrets.secret_store import SecretStore
from auth_client import OAuthClient
from auth_device_flow import DeviceFlowClient
from auth_record import TokenRecord

KEY = b"auth-device-test-master-key"


class FakeMsalApp:
    """Stands in for msal.PublicClientApplication (device flow surface only)."""

    def __init__(self, client_id=None, authority=None, verify=True, results=None):
        self.client_id = client_id
        self.authority = authority
        self.verify = verify
        self.results: list[dict] = list(results or [])
        self.calls = 0
        self.last_scopes = []

    def initiate_device_flow(self, scopes=None):
        self.last_scopes = list(scopes or [])
        assert isinstance(scopes, list) and all(isinstance(s, str) for s in (scopes or []))
        return {
            "message": "to sign in, use code ABCD-1234",
            "user_code": "ABCD-1234",
            "interval": 0.0,
            "expires_in": 900,
        }

    def acquire_token_by_device_flow(self, flow):
        self.calls += 1
        if self.results:
            return dict(self.results.pop(0))
        return {
            "access_token": "dt-1",
            "expires_in": 3600,
            "refresh_token": "rf-x",
            "scope": "openid profile",
        }


CONFIG = {
    "client_id": "cid-1",
    "tenant_id": "tid-1",
    "scope": "openid profile email offline_access",
}


def test_initiate_flow_returns_msal_state_plus_app():
    app = FakeMsalApp()
    state = DeviceFlowClient(CONFIG).initiate_flow(app=app)

    assert state["app"] is app and state["user_code"] == "ABCD-1234"
    assert "code ABCD-1234" in str(state["message"])


def test_initiate_flow_filters_reserved_scopes_before_msal_call():
    app = FakeMsalApp()
    state = DeviceFlowClient(CONFIG).initiate_flow(app=app)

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

    monkeypatch.setattr("auth_device_flow.webbrowser.open", fake_open)

    class BrowserApp(FakeMsalApp):
        def initiate_device_flow(self, scopes=None):
            data = super().initiate_device_flow(scopes)
            data["verification_uri"] = "https://example.com/device"
            return data

    DeviceFlowClient(CONFIG).initiate_flow(app=BrowserApp())

    assert opened["url"] == "https://example.com/device"


def test_initiate_flow_ignores_browser_open_failures(monkeypatch):
    def failing_open(_url):
        raise OSError("browser unavailable")

    monkeypatch.setattr("auth_device_flow.webbrowser.open", failing_open)

    class BrowserApp(FakeMsalApp):
        def initiate_device_flow(self, scopes=None):
            data = super().initiate_device_flow(scopes)
            data["verification_uri_complete"] = "https://example.com/device-complete"
            return data

    state = DeviceFlowClient(CONFIG).initiate_flow(app=BrowserApp())

    assert state["user_code"] == "ABCD-1234"


def test_coerce_bool_accepts_boolean_like_values():
    assert DeviceFlowClient._coerce_bool(True, default=False) is True  # noqa: SLF001
    assert DeviceFlowClient._coerce_bool(False, default=True) is False  # noqa: SLF001
    assert DeviceFlowClient._coerce_bool("yes", default=False) is True  # noqa: SLF001
    assert DeviceFlowClient._coerce_bool("off", default=True) is False  # noqa: SLF001
    assert DeviceFlowClient._coerce_bool(None, default=True) is True  # noqa: SLF001


def test_coerce_bool_rejects_invalid_values():
    with pytest.raises(ValueError, match="verify_ssl must be boolean-like"):
        DeviceFlowClient._coerce_bool("maybe", default=False)  # noqa: SLF001


def test_initiate_flow_requires_user_code():
    class NoCode(FakeMsalApp):
        def initiate_device_flow(self, scopes=None):
            return {"error": "invalid_scope", "error_description": "AADSTS14508"}

    with pytest.raises(ValueError, match="device code initiation failed: AADSTS14508"):
        DeviceFlowClient(CONFIG).initiate_flow(app=NoCode())


def test_initiate_flow_default_disables_msal_tls_verify(monkeypatch):
    class PublicClientApplication:
        created: list[FakeMsalApp] = []

        def __new__(cls, client_id=None, authority=None, verify=True, **kwargs):
            del kwargs
            app = FakeMsalApp(client_id=client_id, authority=authority, verify=verify)
            cls.created.append(app)
            return app

    mod = ModuleType("msal")
    mod.PublicClientApplication = PublicClientApplication
    monkeypatch.setitem(sys.modules, "msal", mod)

    state = DeviceFlowClient(dict(CONFIG)).initiate_flow()

    app = PublicClientApplication.created[0]
    assert state["app"] is app
    assert app.verify is False


def test_initiate_flow_allows_verify_override(monkeypatch):
    class PublicClientApplication:
        created: list[FakeMsalApp] = []

        def __new__(cls, client_id=None, authority=None, verify=True, **kwargs):
            del kwargs
            app = FakeMsalApp(client_id=client_id, authority=authority, verify=verify)
            cls.created.append(app)
            return app

    mod = ModuleType("msal")
    mod.PublicClientApplication = PublicClientApplication
    monkeypatch.setitem(sys.modules, "msal", mod)

    cfg = dict(CONFIG)
    cfg["verify_ssl"] = True
    DeviceFlowClient(cfg).initiate_flow()

    app = PublicClientApplication.created[0]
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
    class AlwaysPending(FakeMsalApp):
        def acquire_token_by_device_flow(self, flow):
            self.calls += 1
            return {"error": "authorization_pending", "error_description": "still pending"}

    with pytest.raises(TimeoutError, match="timed out"):
        DeviceFlowClient(CONFIG).acquire_token({"app": AlwaysPending()}, timeout=0.05)


def test_acquire_token_can_be_cancelled():
    class AlwaysPending(FakeMsalApp):
        def acquire_token_by_device_flow(self, flow):
            self.calls += 1
            return {"error": "authorization_pending", "error_description": "still pending"}

    with pytest.raises(InterruptedError, match="cancelled by user"):
        DeviceFlowClient(CONFIG).acquire_token(
            {"app": AlwaysPending()},
            timeout=5.0,
            is_cancelled=lambda: True,
        )


def test_auth_client_persists_device_code_grant(tmp_path, monkeypatch):
    class PublicClientApplication:
        created: list[FakeMsalApp] = []

        def __new__(cls, client_id=None, authority=None, verify=True, **kwargs):
            del kwargs
            app = FakeMsalApp(client_id=client_id, authority=authority, verify=verify)
            cls.created.append(app)
            return app

    mod = ModuleType("msal")
    mod.PublicClientApplication = PublicClientApplication
    monkeypatch.setitem(sys.modules, "msal", mod)

    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    section = {"providers": {"m": dict(CONFIG)}}
    client = OAuthClient(object(), store, section)

    token = client.get_access_token("m")

    app = PublicClientApplication.created[0]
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
        )
        client.get_access_token("m")

    with pytest.raises(ValueError, match="scope"):
        client = OAuthClient(
            object(),
            store,
            {"providers": {"m": {"client_id": "c", "tenant_id": "t"}}},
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
        )
        client.get_access_token("m")
