"""Tests for the auth OAuthClient grant flows (fake token endpoint)."""

import json
import time

import pytest

from brave.core.secrets.secret_store import SecretStore
from http_client import HttpClient
from auth_client import OAuthClient
from auth_record import TokenRecord

KEY = b"auth-client-test-master-key"


def _client(tmp_path, token_url, store_file="secrets.enc", section=None):
    if section is None:
        section = {
            "providers": {
                "a": {"flow": "client_credentials", "token_url": token_url, "client_id": "id-a"}
            }
        }
    store = SecretStore(path=tmp_path / store_file, master_key=KEY)
    return OAuthClient(HttpClient(base_url="", timeout=5), store, section), store


def _seed(store, access_token="old", refresh_token=None, expires_in_seconds=-10):
    record = TokenRecord(
        access_token=access_token,
        expires_at=time.time() + expires_in_seconds,
        refresh_token=refresh_token,
    )
    store.set("auth.a.token", json.dumps(record.as_json()))


def test_fetch_stores_token_encrypted_at_rest(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")

    token = client.get_access_token("a")

    assert token == "cc-1"
    raw = (tmp_path / "secrets.enc").read_bytes()  # ciphertext only at rest, no plaintext
    assert raw.startswith(b"BRAVESEC1") and b"cc-1" not in raw
    reloaded_store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    record = TokenRecord.from_json(json.loads(reloaded_store.get("auth.a.token")))
    assert record.access_token == "cc-1" and record.expires_at > time.time() + 3000
    assert "scope" not in auth_server["grants"][0]  # scope omitted when unconfigured


def test_reuses_unexpired_record_without_new_request(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")

    first = client.get_access_token("a")
    second = client.get_access_token("a")

    assert first == second == "cc-1" and len(auth_server["grants"]) == 1


def test_skew_window_forces_refetch(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")
    # still valid for ~5s but inside the default 30s skew => refetched now.
    _seed(store, expires_in_seconds=+5)

    assert client.get_access_token("a") == "cc-1" and len(auth_server["grants"]) == 1


def test_expired_record_triggers_client_credentials_with_scope(auth_server, tmp_path):
    section = {
        "providers": {
            "a": {
                "flow": "client_credentials",
                "token_url": f"{auth_server['url']}/token",
                "client_id": "id-a",
                "scope": "openid profile email",
            },
        }
    }
    client, store = _client(tmp_path, auth_server["url"], section=section)
    store.set("auth.a.client_secret", "secret-a")
    _seed(store)

    assert client.get_access_token("a") == "cc-1"
    grant = auth_server["grants"][0]
    assert grant["grant_type"] == "client_credentials" and grant["scope"] == "openid profile email"


def test_refresh_grant_used_when_stored_and_valid(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")
    _seed(store, refresh_token="good-rf")

    assert client.get_access_token("a") == "rf-1" and len(auth_server["grants"]) == 1
    grant = auth_server["grants"][0]
    assert grant["grant_type"] == "refresh_token" and grant["refresh_token"] == "good-rf"
    reloaded_store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    record = TokenRecord.from_json(json.loads(reloaded_store.get("auth.a.token")))
    assert record.refresh_token == "next-rf"  # rotated refresh token persisted


def test_refresh_falls_back_to_client_credentials_on_4xx(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")
    _seed(store, refresh_token="stale")

    assert client.get_access_token("a") == "cc-2"  # failed attempt consumed number one
    types = [g["grant_type"] for g in auth_server["grants"]]
    assert types == ["refresh_token", "client_credentials"]


def test_request_adds_bearer_header_and_passes_kwargs(auth_server, tmp_path):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")

    response = client.request("a", "GET", f"{auth_server['url']}/resource", params={"q": "y"})

    assert response.json["path"] == "/resource"
    assert response.json["auth"] == "Bearer cc-1"
    assert response.json["query"]["q"] == ["y"]


def test_secret_from_env_when_absent_from_store(auth_server, tmp_path, monkeypatch):
    client, _ = _client(tmp_path, f"{auth_server['url']}/token")
    monkeypatch.setenv("BRAVE_AUTH__A__CLIENT_SECRET", "secret-a")

    assert client.get_access_token("a") == "cc-1"


def test_secret_store_takes_precedence_over_env(auth_server, tmp_path, monkeypatch):
    client, store = _client(tmp_path, f"{auth_server['url']}/token")
    store.set("auth.a.client_secret", "secret-a")  # valid credentials beat the wrong env value:
    monkeypatch.setenv("BRAVE_AUTH__A__CLIENT_SECRET", "wrong-env-secret")

    assert client.get_access_token("a") == "cc-1"


def test_missing_secret_raises(auth_server, tmp_path, monkeypatch):
    client, _ = _client(tmp_path, f"{auth_server['url']}/token")
    monkeypatch.delenv("BRAVE_AUTH__A__CLIENT_SECRET", raising=False)

    with pytest.raises(ValueError, match="client secret"):
        client.get_access_token("a")


def test_device_code_flow_cancel_updates_footer_and_closes_popup(tmp_path, monkeypatch):
    class AppStub:
        def __init__(self):
            self.messages = []
            self.popup_opened = False
            self.popup_closed = False
            self.thread_dispatch_calls = 0

        def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
            self.thread_dispatch_calls += 1
            return callback(*args, **kwargs)

        def set_footer_message(self, text):
            self.messages.append(str(text))

        def open_auth_device_popup(self, _title, _message, cancel_event):
            self.popup_opened = True
            cancel_event.set()

        def close_auth_device_popup(self):
            self.popup_closed = True

    section = {
        "providers": {
            "m": {
                "flow": "device_code",
                "client_id": "id-m",
                "tenant_id": "tenant-m",
                "scope": "openid profile email",
            }
        }
    }
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section)
    app = AppStub()

    class FakeDeviceFlowClient:
        def __init__(self, _provider_config):
            pass

        def initiate_flow(self):
            return {"message": "use code ABCD-1234", "app": object(), "interval": 0.0}

        def acquire_token(self, _state, timeout=1800.0, is_cancelled=None):
            del timeout
            if callable(is_cancelled) and is_cancelled():
                raise InterruptedError("device code flow cancelled by user")
            return {"access_token": "dt-1", "expires_in": 3600}

    monkeypatch.setattr("auth_client.DeviceFlowClient", FakeDeviceFlowClient)

    with pytest.raises(ValueError, match="cancelled by user"):
        client.get_access_token("m", app=app)

    assert app.popup_opened is True
    assert app.popup_closed is True
    assert app.thread_dispatch_calls >= 2
    assert "auth flow cancelled" in app.messages


def test_configured_basic_auth_popup_is_saved_and_used(auth_server, tmp_path):
    class AppStub:
        def __init__(self):
            self.thread_dispatch_calls = 0

        def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
            self.thread_dispatch_calls += 1
            return callback(*args, **kwargs)

        def open_auth_credentials_popup(
            self,
            provider,
            default_auth_type,
            message,
            result_holder,
            done_event,
        ):
            del provider, default_auth_type, message
            result_holder.clear()
            result_holder["auth_type"] = "basic"
            result_holder["username"] = "alice"
            result_holder["password"] = "secret"
            done_event.set()

        def set_footer_message(self, _text):
            return None

    section = {"providers": {"a": {"flow": "basic"}}}
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section)

    app = AppStub()
    response = client.request("a", "GET", f"{auth_server['url']}/resource", app=app)

    assert response.json["auth"].startswith("Basic ")
    assert store.get("auth.a.auth_type") == "basic"
    assert store.get("auth.a.basic.username") == "alice"
    assert app.thread_dispatch_calls >= 1


def test_device_popup_cancel_adds_recovery_notification(tmp_path, monkeypatch):
    notifications: list[tuple[str, str, str, str]] = []

    class _RuntimeStub:
        def open_auth_device_popup(self, _title, _message, cancel_event):
            cancel_event.set()

        def close_auth_device_popup(self):
            return None

        def push_notification(self, severity, source, text, action_command=None):  # noqa: ANN001
            notifications.append((severity, source, text, str(action_command or "")))

    class AppStub:
        def __init__(self):
            self.messages = []
            self.runtime = _RuntimeStub()

        def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
            return callback(*args, **kwargs)

        def set_footer_message(self, text):
            self.messages.append(str(text))

        def open_auth_device_popup(self, _title, _message, _cancel_event):
            raise AssertionError("runtime popup host should handle device popup callbacks")

        def close_auth_device_popup(self):
            raise AssertionError("runtime popup host should handle popup close")

    section = {
        "providers": {
            "m": {
                "flow": "device_code",
                "client_id": "id-m",
                "tenant_id": "tenant-m",
                "scope": "openid profile email",
            }
        }
    }
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section)
    app = AppStub()

    class FakeDeviceFlowClient:
        def __init__(self, _provider_config):
            pass

        def initiate_flow(self):
            return {"message": "use code ABCD-1234", "app": object(), "interval": 0.0}

        def acquire_token(self, _state, timeout=1800.0, is_cancelled=None):
            del timeout
            if callable(is_cancelled) and is_cancelled():
                raise InterruptedError("device code flow cancelled by user")
            return {"access_token": "dt-1", "expires_in": 3600}

    monkeypatch.setattr("auth_client.DeviceFlowClient", FakeDeviceFlowClient)

    with pytest.raises(ValueError, match="cancelled by user"):
        client.get_access_token("m", app=app)

    assert notifications == [
        (
            "warning",
            "auth",
            "auth device flow cancelled; choose /login to restart sign-in",
            "/login m",
        )
    ]


def test_401_reprompts_and_retries_with_updated_bearer(tmp_path):
    class _Response:
        def __init__(self, status, payload=None):
            self.status = status
            self.text = ""
            self.json = payload or {}

    class _HttpStub:
        def __init__(self):
            self.calls = []

        def request(self, method, target, **kwargs):
            snapshot = dict(kwargs)
            snapshot["headers"] = dict(kwargs.get("headers") or {})
            self.calls.append((method, target, snapshot))
            if len(self.calls) == 1:
                return _Response(401, {"ok": False})
            return _Response(200, {"ok": True})

    class AppStub:
        def __init__(self):
            self.messages = []
            self._first = True

        def set_footer_message(self, text):
            self.messages.append(str(text))

        def open_auth_credentials_popup(
            self,
            provider,
            default_auth_type,
            message,
            result_holder,
            done_event,
        ):
            del provider, default_auth_type, message
            result_holder.clear()
            result_holder["auth_type"] = "authorization_header"
            result_holder["authorization_header"] = "Bearer popup-token"
            done_event.set()

    http = _HttpStub()
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    store.set("auth.a.auth_type", "authorization_header")
    store.set("auth.a.authorization_header.value", "Bearer stored-token")
    client = OAuthClient(http, store, {"providers": {"a": {"flow": "authorization_header"}}})

    response = client.request("a", "GET", "https://example/resource", app=AppStub())

    assert response.status == 200
    assert len(http.calls) == 2
    first_auth = http.calls[0][2]["headers"]["Authorization"]
    second_auth = http.calls[1][2]["headers"]["Authorization"]
    assert first_auth == "Bearer stored-token"
    assert second_auth == "Bearer popup-token"


def test_personal_access_token_flow_uses_bearer_header(tmp_path):
    class _Response:
        def __init__(self):
            self.status = 200
            self.text = ""
            self.json = {"ok": True}

    class _HttpStub:
        def __init__(self):
            self.calls = []

        def request(self, method, target, **kwargs):
            self.calls.append((method, target, dict(kwargs)))
            return _Response()

    http = _HttpStub()
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    store.set("auth.a.auth_type", "personal_access_token")
    store.set("auth.a.personal_access_token.token", "ghp-test-token")
    client = OAuthClient(http, store, {"providers": {"a": {"flow": "personal_access_token"}}})

    response = client.request("a", "GET", "https://example/resource")

    assert response.status == 200
    assert http.calls[0][2]["headers"]["Authorization"] == "Bearer ghp-test-token"



def test_authorization_header_popup_cancelled_raises_cancelled_error(tmp_path):
    class _AppStub:
        def __init__(self) -> None:
            self.messages: list[str] = []
            self.runtime = self
            self.notifications: list[dict[str, str]] = []

        def set_footer_message(self, text: str) -> None:
            self.messages.append(str(text))

        def push_notification(self, **kwargs):  # noqa: ANN003
            self.notifications.append({key: str(value) for key, value in kwargs.items()})

        def open_auth_credentials_popup(
            self,
            provider,  # noqa: ANN001
            default_auth_type,  # noqa: ANN001
            message,  # noqa: ANN001
            result_holder,  # noqa: ANN001
            done_event,  # noqa: ANN001
        ) -> None:
            del provider, default_auth_type, message
            result_holder.clear()
            result_holder["cancelled"] = "true"
            done_event.set()

    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
        store,
        {"providers": {"a": {"flow": "authorization_header"}}},
    )
    app = _AppStub()

    with pytest.raises(ValueError, match="auth configuration cancelled"):
        client.get_access_token("a", app=app)

    assert "auth configuration popup cancelled" in app.messages
    assert app.notifications and app.notifications[0]["action_command"] == "/login a"

def test_device_code_endpoint_flow_polls_until_token(tmp_path):
    class _Response:
        def __init__(self, status: int, payload: dict[str, object]):
            self.status = status
            self.text = ""
            self.json = payload

    class _HttpStub:
        def __init__(self):
            self.calls = []
            self.poll_count = 0

        def request(self, method, target, **kwargs):
            self.calls.append((method, target, dict(kwargs)))
            if target.endswith("/device/code"):
                return _Response(
                    200,
                    {
                        "device_code": "dc-1",
                        "user_code": "ABCD-EFGH",
                        "verification_uri": "https://github.com/login/device",
                        "interval": 0,
                        "expires_in": 10,
                    },
                )
            self.poll_count += 1
            if self.poll_count == 1:
                return _Response(200, {"error": "authorization_pending"})
            return _Response(200, {"access_token": "gho-token", "expires_in": 3600})

    section = {
        "providers": {
            "copilot": {
                "flow": "device_code",
                "client_id": "id-a",
                "scope": "read:user",
                "device_code_url": "https://github.com/login/device/code",
                "token_url": "https://github.com/login/oauth/access_token",
            }
        }
    }
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(_HttpStub(), store, section)

    token = client.get_access_token("copilot")

    assert token == "gho-token"
    assert "gho-token" in store.get("auth.copilot.token")


def test_device_code_endpoint_flow_keeps_popup_open_on_http_400_pending(tmp_path):
    class _Response:
        def __init__(self, status: int, payload: dict[str, object]):
            self.status = status
            self.text = str(payload)
            self.json = payload

    class _AppStub:
        def __init__(self) -> None:
            self.popup_open = False
            self.popup_events: list[str] = []

        def call_from_thread(self, callback, *args, **kwargs):  # noqa: ANN001
            return callback(*args, **kwargs)

        def open_auth_device_popup(self, *_args, **_kwargs):
            self.popup_open = True
            self.popup_events.append("open")

        def close_auth_device_popup(self):
            self.popup_open = False
            self.popup_events.append("close")

        def set_footer_message(self, _text: str) -> None:
            return

    app = _AppStub()

    class _HttpStub:
        def __init__(self):
            self.calls = []
            self.poll_count = 0

        def request(self, method, target, **kwargs):
            self.calls.append((method, target, dict(kwargs)))
            if target.endswith("/device/code"):
                return _Response(
                    200,
                    {
                        "device_code": "dc-1",
                        "user_code": "ABCD-EFGH",
                        "verification_uri": "https://github.com/login/device",
                        "interval": 0,
                        "expires_in": 10,
                    },
                )
            self.poll_count += 1
            assert app.popup_open is True
            if self.poll_count == 1:
                return _Response(400, {"error": "authorization_pending"})
            return _Response(200, {"access_token": "gho-token", "expires_in": 3600})

    section = {
        "providers": {
            "copilot": {
                "flow": "device_code",
                "client_id": "id-a",
                "scope": "read:user",
                "device_code_url": "https://github.com/login/device/code",
                "token_url": "https://github.com/login/oauth/access_token",
            }
        }
    }
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    store.set("auth.copilot.auth_type", "device_code")
    client = OAuthClient(_HttpStub(), store, section)

    token = client.get_access_token("copilot", app=app)

    assert token == "gho-token"
    assert app.popup_events == ["open", "close"]


def test_unknown_or_incomplete_provider_raises(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    http_client = HttpClient(base_url="", timeout=5)

    with pytest.raises(ValueError, match="unknown auth provider"):
        OAuthClient(http_client, store, {"providers": {}}).get_access_token("nope")
    section = {"providers": {"b": {"token_url": "https://t/token"}}}  # missing client_id
    with pytest.raises(ValueError, match="client_id"):
        OAuthClient(http_client, store, section).get_access_token("b")
    with pytest.raises(ValueError):
        OAuthClient(http_client, store, {"providers": 5})



def test_environment_mode_prefers_explicit_authorization_header_env(tmp_path, monkeypatch):
    class _Response:
        def __init__(self):
            self.status = 200
            self.text = ""
            self.json = {"ok": True}

    class _HttpStub:
        def __init__(self):
            self.calls = []

        def request(self, method, target, **kwargs):
            self.calls.append((method, target, dict(kwargs)))
            return _Response()

    monkeypatch.setenv("BRAVE_AUTH__ENVP__AUTHORIZATION_HEADER", "Custom Auth Header")
    http = _HttpStub()
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(
        http,
        store,
        {"providers": {"envp": {"flow": "environment"}}},
    )

    response = client.request("envp", "GET", "https://example/resource")

    assert response.status == 200
    assert http.calls[0][2]["headers"]["Authorization"] == "Custom Auth Header"


def test_environment_mode_formats_token_env_as_bearer_header(tmp_path, monkeypatch):
    class _Response:
        def __init__(self):
            self.status = 200
            self.text = ""
            self.json = {"ok": True}

    class _HttpStub:
        def __init__(self):
            self.calls = []

        def request(self, method, target, **kwargs):
            self.calls.append((method, target, dict(kwargs)))
            return _Response()

    monkeypatch.setenv("BRAVE_AUTH__ENVT__TOKEN", "token-from-env")
    http = _HttpStub()
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(
        http,
        store,
        {"providers": {"envt": {"flow": "environment"}}},
    )

    response = client.request("envt", "GET", "https://example/resource")

    assert response.status == 200
    assert http.calls[0][2]["headers"]["Authorization"] == "Bearer token-from-env"


def test_provider_level_flow_overrides_env_profile_flow(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    store.set("auth.lcap.authorization_header.value", "Bearer provider-flow-token")
    http_client = HttpClient(base_url="", timeout=5)
    client = OAuthClient(
        http_client,
        store,
        {
            "providers": {
                "lcap": {
                    "default": "pre",
                    "flow": "authorization_header",
                    "env": {
                        "pre": {
                            "flow": "device_code",
                            "client_id": "abc",
                            "token_url": "https://example/token",
                            "device_code_url": "https://example/device",
                        }
                    },
                }
            }
        },
    )

    token = client.get_access_token("lcap", env="pre")

    assert token == "provider-flow-token"
