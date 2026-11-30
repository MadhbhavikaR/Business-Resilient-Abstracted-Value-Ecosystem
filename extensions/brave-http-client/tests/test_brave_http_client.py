"""Tests for the brave-http-client extension against a live local HTTP server."""

import json
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from brave.bootstrap import BootstrapCompositionRoot
from brave.core.config.models import Config
from brave.core.extensions.manifest import ExtensionManifest
from brave.core.extensions.registry import ExtensionRegistry
from brave.engine import Engine
from doubles.extensions.brave_http_client.echo_handler import EchoHandler
from brave_http_client.brave_http_client_http_client import HttpClient
from brave_http_client.brave_http_client_http_connection_error import HttpConnectionError
from brave_http_client.brave_http_client_http_timeout_error import HttpTimeoutError

PLUGIN_DIR = Path(__file__).resolve().parents[3] / "extensions" / "brave-http-client"


@pytest.fixture(scope="module")
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), EchoHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def test_get_returns_json_response(server):
    client = HttpClient(base_url=server, timeout=5)
    response = client.get("/echo", caller="tests")
    assert response.status == 200 and response.ok
    data = response.json
    assert data["method"] == "GET" and data["path"] == "/echo"


def test_query_params_are_encoded(server):
    client = HttpClient(base_url=server, timeout=5)
    response = client.get("/echo", params={"a": "x y", "b": 2}, caller="tests")
    assert response.json["query"]["a"] == ["x y"]
    assert response.json["query"]["b"] == ["2"]


def test_post_sends_json_body(server):
    client = HttpClient(base_url=server, timeout=5)
    response = client.post("/echo", json_body={"k": [1, 2]}, caller="tests")
    data = response.json
    assert data["content_type"] == "application/json"
    assert json.loads(data["body"]) == {"k": [1, 2]}


def test_non_2xx_status_is_returned_not_raised(server):
    client = HttpClient(base_url=server, timeout=5)
    response = client.get("/fail", caller="tests")
    assert response.status == 404 and not response.ok
    assert response.json["error"] == "not found"


def test_timeout_raises_http_timeout_error(server):
    client = HttpClient(base_url=server, timeout=0.3)
    with pytest.raises(HttpTimeoutError):
        client.get("/slow", caller="tests")


def test_connection_failure_raises_http_connection_error():
    client = HttpClient(base_url="http://127.0.0.1:1", timeout=1)
    with pytest.raises(HttpConnectionError):
        client.get("/", caller="tests")


def test_http_client_default_enables_ssl_verification():
    client = HttpClient()
    assert client.verify_ssl is True
    assert client._ssl_context.check_hostname is True


def test_extension_registers_http_client_service(server, tmp_path):
    manifest = ExtensionManifest.from_file(PLUGIN_DIR / "extension.yaml")
    registry = ExtensionRegistry()
    registry.register(manifest)
    config = Config(values={"extensions.brave-http-client.base_url": server})
    engine = Engine(config=config)
    engine.start(registry)
    try:
        service = engine.services.get("http.client")
        assert isinstance(service, HttpClient)
        assert service.verify_ssl is True
        response = service.get("/echo", params={"ping": "1"}, caller="tests")
        assert response.json["query"]["ping"] == ["1"]
        assert engine.run() == []  # pure provider publishes nothing
    finally:
        engine.stop()


def test_extension_allows_verify_ssl_override(server):
    manifest = ExtensionManifest.from_file(PLUGIN_DIR / "extension.yaml")
    registry = ExtensionRegistry()
    registry.register(manifest)
    config = Config(
        values={
            "extensions.brave-http-client.base_url": server,
            "extensions.brave-http-client.verify_ssl": True,
        }
    )
    engine = Engine(config=config)
    engine.start(registry)
    try:
        service = engine.services.get("http.client")
        assert isinstance(service, HttpClient)
        assert service.verify_ssl is True
    finally:
        engine.stop()


def test_build_config_applies_plugin_defaults():
    manifest = ExtensionManifest.from_file(PLUGIN_DIR / "extension.yaml")
    registry = ExtensionRegistry()
    registry.register(manifest)
    config = BootstrapCompositionRoot.build_config(environ={}, extensions=registry, home_path=None)
    assert config.get("extensions.brave-http-client.timeout") == 10
    assert config.get("extensions.brave-http-client.verify_ssl") is True
