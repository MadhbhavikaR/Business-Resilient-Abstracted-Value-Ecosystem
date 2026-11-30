"""Tests for the auth OAuthClient grant flows (fake token endpoint)."""

import json
import time

import pytest

from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_record import TokenRecord
from brave_auth.brave_auth_ui_port import AuthUiPort
from brave.core.secrets.secret_store import SecretStore
from doubles.extensions.brave_auth.fake_device_flow_client import FakeDeviceFlowClient
from doubles.extensions.brave_auth.recording_http import RecordingHttp
from doubles.extensions.brave_auth.response import Response
from brave_http_client.brave_http_client_http_client import HttpClient

KEY = b"auth-client-test-master-key"


def _headless_ui() -> AuthUiPort:
    return AuthUiPort(lambda: None)


def _client(tmp_path, token_url, store_file="secrets.enc", section=None):
    if section is None:
        section = {
            "providers": {"a": {"flow": "client_credentials", "token_url": token_url, "client_id": "id-a"}}
        }
    store = SecretStore(path=tmp_path / store_file, master_key=KEY)
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section, ui=_headless_ui())
    return client, store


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


def test_device_code_endpoint_flow_polls_until_token(tmp_path, capsys):
    http = RecordingHttp(
        [
            Response(
                200,
                {
                    "device_code": "dc-1",
                    "user_code": "ABCD-EFGH",
                    "verification_uri": "https://github.com/login/device",
                    "interval": 0,
                    "expires_in": 10,
                },
            ),
            Response(400, {"error": "authorization_pending"}),
            Response(200, {"access_token": "gho-token", "expires_in": 3600}),
        ]
    )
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
    client = OAuthClient(http, store, section, ui=_headless_ui())

    token = client.get_access_token("copilot")

    assert token == "gho-token"
    assert len(http.calls) == 3
    assert "ABCD-EFGH" in capsys.readouterr().out


def test_device_code_flow_prints_code_when_headless(tmp_path, monkeypatch, capsys):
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
    client = OAuthClient(HttpClient(base_url="", timeout=5), store, section, ui=_headless_ui())
    monkeypatch.setattr("brave_auth.brave_auth_client.DeviceFlowClient", FakeDeviceFlowClient)

    assert client.get_access_token("m") == "dt-1"
    assert "use code ABCD-1234" in capsys.readouterr().out


def test_unknown_or_incomplete_provider_raises(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    http_client = HttpClient(base_url="", timeout=5)
    ui = _headless_ui()

    with pytest.raises(ValueError, match="unknown auth provider"):
        OAuthClient(http_client, store, {"providers": {}}, ui=ui).get_access_token("nope")
    section = {"providers": {"b": {"token_url": "https://t/token"}}}  # missing client_id
    with pytest.raises(ValueError, match="client_id"):
        OAuthClient(http_client, store, section, ui=ui).get_access_token("b")
    with pytest.raises(ValueError):
        OAuthClient(http_client, store, {"providers": 5}, ui=ui)


def test_unknown_stored_auth_type_raises_instead_of_falling_back(tmp_path):
    client, store = _client(tmp_path, "https://t/token")
    store.set("auth.a.auth_type", "not_a_real_type")

    with pytest.raises(ValueError, match="unknown stored auth_type 'not_a_real_type'"):
        client.get_access_token("a")


def test_missing_basic_credentials_raise_with_fix_line(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
        store,
        {"providers": {"a": {"flow": "basic"}}},
        ui=_headless_ui(),
    )

    with pytest.raises(ValueError, match="fix: store auth.a.basic.username"):
        client.request("a", "GET", "https://example/resource")


def test_missing_personal_access_token_raises_with_fix_line(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
        store,
        {"providers": {"a": {"flow": "personal_access_token"}}},
        ui=_headless_ui(),
    )

    with pytest.raises(ValueError, match="fix: store auth.a.personal_access_token.token"):
        client.request("a", "GET", "https://example/resource")


def test_missing_authorization_header_raises_with_fix_line(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
        store,
        {"providers": {"a": {"flow": "authorization_header"}}},
        ui=_headless_ui(),
    )

    with pytest.raises(ValueError, match="fix: store auth.a.authorization_header.value"):
        client.request("a", "GET", "https://example/resource")


def test_stored_basic_credentials_produce_basic_header(auth_server, tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    store.set("auth.a.basic.username", "alice")
    store.set("auth.a.basic.password", "secret")
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
        store,
        {"providers": {"a": {"flow": "basic"}}},
        ui=_headless_ui(),
    )

    response = client.request("a", "GET", f"{auth_server['url']}/resource")

    assert response.json["auth"].startswith("Basic ")


def test_unauthorized_response_is_returned_without_retry(tmp_path):
    http = RecordingHttp([Response(401, {"ok": False})])
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    store.set("auth.a.authorization_header.value", "Bearer stale-token")
    client = OAuthClient(
        http,
        store,
        {"providers": {"a": {"flow": "authorization_header"}}},
        ui=_headless_ui(),
    )

    response = client.request("a", "GET", "https://example/resource")

    assert response.status == 401
    assert len(http.calls) == 1


def test_environment_mode_prefers_explicit_authorization_header_env(tmp_path, monkeypatch):
    http = RecordingHttp([Response(200, {"ok": True})])
    monkeypatch.setenv("BRAVE_AUTH__ENVP__AUTHORIZATION_HEADER", "Custom Auth Header")
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(
        http,
        store,
        {"providers": {"envp": {"flow": "environment"}}},
        ui=_headless_ui(),
    )

    response = client.request("envp", "GET", "https://example/resource")

    assert response.status == 200
    assert http.calls[0][2]["headers"]["Authorization"] == "Custom Auth Header"


def test_environment_mode_formats_token_env_as_bearer_header(tmp_path, monkeypatch):
    http = RecordingHttp([Response(200, {"ok": True})])
    monkeypatch.setenv("BRAVE_AUTH__ENVT__TOKEN", "token-from-env")
    store = SecretStore(path=tmp_path / "secrets.enc", master_key=KEY)
    client = OAuthClient(
        http,
        store,
        {"providers": {"envt": {"flow": "environment"}}},
        ui=_headless_ui(),
    )

    response = client.request("envt", "GET", "https://example/resource")

    assert response.status == 200
    assert http.calls[0][2]["headers"]["Authorization"] == "Bearer token-from-env"


def test_provider_level_flow_overrides_env_profile_flow(tmp_path):
    store = SecretStore(path=tmp_path / "s.enc", master_key=KEY)
    store.set("auth.lcap.authorization_header.value", "provider-flow-token")
    client = OAuthClient(
        HttpClient(base_url="", timeout=5),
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
        ui=_headless_ui(),
    )

    token = client.get_access_token("lcap", env="pre")

    assert token == "provider-flow-token"
