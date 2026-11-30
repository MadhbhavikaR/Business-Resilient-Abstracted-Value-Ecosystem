"""Engine-level tests for the auth extension (service publication end-to-end)."""

from pathlib import Path

import pytest

from brave.core.config.models import Config
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.core.secrets.secret_store import SecretStore
from brave.engine.context import EngineContext
from brave.engine.engine import Engine
from brave.engine.services import ServiceRegistry
from brave_http_client.brave_http_client_http_client import HttpClient
from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_ext import AuthExtension

REPO = Path(__file__).resolve().parents[3]


def test_engine_registers_http_and_auth_services(auth_server, tmp_path, monkeypatch):
    url = auth_server["url"]
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "home"))  # isolated user home for the store
    SecretStore().set("auth.microsoft.client_secret", "secret-a")

    registry = ExtensionRegistry()
    for directory in (REPO / "extensions" / "brave-http-client", REPO / "extensions" / "brave-auth"):
        registry.register(ExtensionManifest.from_file(directory / "extension.yaml"))
    config = Config(
        values={
            "extensions.brave-auth.providers.microsoft.flow": "client_credentials",
            "extensions.brave-auth.providers.microsoft.token_url": f"{url}/token",
            "extensions.brave-auth.providers.microsoft.client_id": "id-a",
            "extensions.brave-auth.providers.microsoft.scope": "openid profile email offline_access",
        }
    )

    engine = Engine(config=config)
    engine.services.add("secrets.store", SecretStore())
    try:
        engine.start(registry)
        assert isinstance(engine.services.get("http.client"), HttpClient)
        client = engine.services.get("auth")
        assert isinstance(client, OAuthClient)

        response = client.request("microsoft", "GET", f"{url}/resource")

        assert len(auth_server["grants"]) == 1
        assert auth_server["grants"][0]["grant_type"] == "client_credentials"
        assert auth_server["grants"][0]["scope"] == ("openid profile email offline_access")
        assert response.json["auth"] == "Bearer cc-1"
        assert engine.run() == []  # service providers publish nothing
    finally:
        engine.stop()


def test_provide_services_builds_client_from_flattened_section(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "home"))

    extension = AuthExtension()
    extension.on_initialize({"providers.microsoft.token_url": "https://t/token"})  # flat keys
    services = ServiceRegistry()
    services.add("http.client", HttpClient(base_url="", timeout=5))
    services.add("secrets.store", SecretStore())
    context = EngineContext(name="brave-auth", config=Config(values={}), bus=None, services=services)

    provided = extension.provide_services(context)

    assert set(provided) == {"auth"} and isinstance(extension.client, OAuthClient)


def test_provide_services_requires_http_client_service(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "home"))

    extension = AuthExtension()
    extension.on_initialize({})
    context = EngineContext(name="brave-auth", config=Config(values={}), bus=None)

    with pytest.raises(KeyError):
        extension.provide_services(context)


def test_provide_services_requires_secret_store_service(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAVE_HOME", str(tmp_path / "home"))

    extension = AuthExtension()
    extension.on_initialize({})
    services = ServiceRegistry()
    services.add("http.client", HttpClient(base_url="", timeout=5))
    context = EngineContext(name="brave-auth", config=Config(values={}), bus=None, services=services)

    with pytest.raises(KeyError, match="secrets.store"):
        extension.provide_services(context)


def test_run_publishes_nothing():
    assert AuthExtension().run(None) == []
