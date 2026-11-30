"""Tests for brave-browser-cdp spec loading, route matching, flow building, and analysis outputs."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from brave_browser_cdp.brave_browser_cdp_ext import BraveBrowserCdpExtension
from brave_browser_cdp_services import brave_browser_cdp_browser_locator
from brave_browser_cdp_services.brave_browser_cdp_analyze_service import BraveBrowserCdpAnalyzeService
from brave_browser_cdp_services.brave_browser_cdp_bindings import BraveBrowserCdpBindings
from brave_browser_cdp_services.brave_browser_cdp_browser_locator import BrowserLocator
from brave_browser_cdp_services.brave_browser_cdp_browser_recorder import BrowserRecorder
from brave_browser_cdp_services.brave_browser_cdp_capture_store import CaptureStore
from brave_browser_cdp_services.brave_browser_cdp_flow_builder import FlowBuilder
from brave_browser_cdp_services.brave_browser_cdp_flow_script import FlowScript
from brave_browser_cdp_services.brave_browser_cdp_flow_step import FlowStep
from brave_browser_cdp_services.brave_browser_cdp_mermaid_renderer import MermaidRenderer
from brave_browser_cdp_services.brave_browser_cdp_openapi_index import OpenApiIndex
from brave_browser_cdp_services.brave_browser_cdp_redactor import Redactor
from brave_browser_cdp_services.brave_browser_cdp_ref_resolver import RefResolver
from brave_browser_cdp_services.brave_browser_cdp_route_matcher import RouteMatcher
from brave_browser_cdp_services.brave_browser_cdp_screen_writer import ScreenWriter
from brave_browser_cdp_services.brave_browser_cdp_settings import BraveBrowserCdpSettings
from brave_browser_cdp_services.brave_browser_cdp_spec_loader import SpecLoader

_SETTINGS_CONFIG: dict[str, Any] = {
    "browser": "edge",
    "browser_path": "/usr/bin/edge",
    "cdp_port": 9222,
    "profile_dir": "test-profile",
    "capture_timeout_seconds": 30,
    "auth_provider": "",
    "auth_env": "",
}


def _settings(**overrides: object) -> BraveBrowserCdpSettings:
    config = {**_SETTINGS_CONFIG, **overrides}
    if "profile_dir" not in overrides:
        config["profile_dir"] = tempfile.gettempdir() + "/brave-browser-cdp-test-profile"
    return BraveBrowserCdpSettings.from_mapping(config)


def _spec() -> dict[str, Any]:
    return {
        "openapi": "3.0.3",
        "servers": [{"url": "https://api.example.com/v1"}],
        "paths": {
            "/orders": {
                "get": {
                    "operationId": "listOrders",
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {"schema": {"$ref": "#/components/schemas/Order"}}
                            }
                        }
                    },
                }
            },
            "/orders/{orderId}": {"get": {"operationId": "getOrder", "responses": {}}},
            "/orders/recent": {"get": {"operationId": "recentOrders", "responses": {}}},
        },
        "components": {
            "schemas": {
                "Order": {
                    "type": "array",
                    "items": {"type": "object", "properties": {"id": {}, "total": {}}},
                }
            }
        },
    }


def _capture() -> dict[str, Any]:
    return {
        "start_path": "/orders",
        "pages": [
            {
                "path": "/orders",
                "title": "Orders",
                "screenshot": "screenshots/001-orders.png",
                "elements": [
                    {
                        "kind": "field",
                        "tag": "input",
                        "type": "text",
                        "name": "q",
                        "label": "Search",
                        "id": "",
                    },
                    {"kind": "action", "tag": "button", "type": "", "name": "", "label": "Go", "id": ""},
                    {"kind": "link", "tag": "a", "type": "", "name": "", "label": "Detail", "id": ""},
                ],
            },
            {"path": "/orders/{id}", "title": "Detail", "screenshot": "screenshots/002.png", "elements": []},
        ],
        "transitions": [{"from": "/orders", "to": "/orders/{id}", "trigger": "click a"}],
        "api_calls": [
            {
                "page": "/orders",
                "method": "GET",
                "path": "/v1/orders",
                "query_keys": ["page"],
                "status": 200,
                "request_shape": None,
                "response_shape": [{"id": "number"}],
            },
            {
                "page": "/orders/{id}",
                "method": "GET",
                "path": "/v1/orders/{id}",
                "query_keys": [],
                "status": 200,
                "request_shape": None,
                "response_shape": {"total": "number"},
            },
            {
                "page": "/orders",
                "method": "POST",
                "path": "/telemetry",
                "query_keys": [],
                "status": 204,
                "request_shape": {"event": "string"},
                "response_shape": None,
            },
        ],
    }


def test_ref_resolver_expands_internal_refs_and_breaks_cycles() -> None:
    document = {
        "components": {
            "schemas": {
                "Node": {"type": "object", "properties": {"child": {"$ref": "#/components/schemas/Node"}}}
            }
        },
        "paths": {"/n": {"get": {"schema": {"$ref": "#/components/schemas/Node"}}}},
    }
    resolved = RefResolver(document).resolve()
    schema = resolved["paths"]["/n"]["get"]["schema"]
    assert schema["type"] == "object"
    assert schema["properties"]["child"] == {"type": "object", "description": "circular reference"}


def test_ref_resolver_rejects_external_refs() -> None:
    with pytest.raises(ValueError, match="external \\$ref"):
        RefResolver({"paths": {"/a": {"get": {"$ref": "other.yaml#/x"}}}}).resolve()


def test_openapi_index_applies_server_base_path_and_response_fields() -> None:
    operations = OpenApiIndex(RefResolver(_spec()).resolve()).operations()
    by_id = {operation.operation_id: operation for operation in operations}
    assert by_id["listOrders"].path == "/v1/orders"
    assert by_id["listOrders"].response_fields == ("id", "total")


def test_route_matcher_prefers_literal_segments_over_parameters() -> None:
    operations = OpenApiIndex(RefResolver(_spec()).resolve()).operations()
    matcher = RouteMatcher(operations)
    assert matcher.match("GET", "/v1/orders/recent").operation_id == "recentOrders"
    assert matcher.match("GET", "/v1/orders/42").operation_id == "getOrder"
    assert matcher.match("POST", "/v1/orders/42") is None
    assert matcher.match("GET", "/v1/unknown") is None


def test_redactor_drops_secret_values_and_keeps_shape() -> None:
    shape = Redactor.json_shape({"accessToken": "abc", "total": 3})
    assert shape["accessToken"] == "redacted"
    assert shape["total"] == "number"
    assert "abc" not in json.dumps(shape)


def test_redactor_replaces_numeric_and_uuid_segments() -> None:
    assert Redactor.normalize_path("https://x.test/orders/42/items") == "/orders/{id}/items"
    assert Redactor.normalize_path("https://x.test/a/3f2504e0-4f89-11d3-9a0c-0305e82c3301") == "/a/{id}"


def test_spec_loader_rejects_html_and_http_urls(tmp_path: Path) -> None:
    loader = SpecLoader(BraveBrowserCdpBindings())
    html = tmp_path / "page.yaml"
    html.write_text("<html><body>login</body></html>", encoding="utf-8")
    with pytest.raises(ValueError, match="HTML page"):
        loader.load(str(html), _settings())
    with pytest.raises(ValueError, match="must use https"):
        loader.load("http://docs.example.com/swagger.json", _settings())


def test_spec_loader_accepts_swagger_2_json_file(tmp_path: Path) -> None:
    swagger = tmp_path / "swagger.json"
    swagger.write_text(json.dumps({"swagger": "2.0", "basePath": "/api", "paths": {}}), encoding="utf-8")
    document = SpecLoader(BraveBrowserCdpBindings()).load(str(swagger), _settings())
    assert document["basePath"] == "/api"


def test_spec_loader_fails_when_url_needs_missing_brave_http_client() -> None:
    with pytest.raises(RuntimeError, match="http.client"):
        SpecLoader(BraveBrowserCdpBindings()).load("https://docs.example.com/swagger.json", _settings())


def test_spec_loader_sends_auth_token_from_auth_service() -> None:
    calls: dict[str, Any] = {}

    class FakeAuth:
        def get_access_token(self, provider: str, env: str | None = None) -> str:
            calls["provider"] = provider
            return "tok-1"

    class FakeHttp:
        def request(self, method: str, url: str, caller: str, headers: dict[str, str]) -> SimpleNamespace:
            calls["headers"] = headers
            return SimpleNamespace(ok=True, status=200, content=b'{"openapi": "3.0.0", "paths": {}}')

    bindings = BraveBrowserCdpBindings()
    bindings.auth_service = FakeAuth()
    bindings.brave_http_client = FakeHttp()
    document = SpecLoader(bindings).load(
        "https://docs.example.com/openapi.json", _settings(auth_provider="corp")
    )
    assert document["openapi"] == "3.0.0"
    assert calls == {"provider": "corp", "headers": {"Authorization": "Bearer tok-1"}}


def test_flow_script_rejects_unknown_action(tmp_path: Path) -> None:
    flow = tmp_path / "flow.yaml"
    flow.write_text("steps:\n  - action: hover\n    selector: '#a'\n", encoding="utf-8")
    with pytest.raises(ValueError, match="flow step 1"):
        FlowScript.load(str(flow))


def test_settings_name_missing_keys() -> None:
    with pytest.raises(ValueError, match="missing"):
        BraveBrowserCdpSettings.from_mapping({"cdp_port": 9222})


def test_settings_reject_unknown_browser() -> None:
    with pytest.raises(ValueError, match="browser must be one of"):
        _settings(browser="firefox")


def test_browser_locator_fails_with_fix_when_no_browser_is_installed(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        brave_browser_cdp_browser_locator,
        "_INSTALL_PATHS",
        {"linux": {name: (str(tmp_path / name),) for name in ("edge", "chrome", "brave")}},
    )
    monkeypatch.setattr(brave_browser_cdp_browser_locator.sys, "platform", "linux")
    with pytest.raises(RuntimeError, match="browser_path"):
        BrowserLocator.resolve("auto", None)


def test_browser_locator_prefers_configured_path_over_auto_detect(tmp_path: Path) -> None:
    executable = tmp_path / "brave"
    executable.write_text("")
    assert BrowserLocator.resolve("brave", executable) == ("brave", executable)


def test_flow_builder_matches_spec_and_keeps_unmatched_calls() -> None:
    model = FlowBuilder().build(_capture(), OpenApiIndex(RefResolver(_spec()).resolve()).operations())
    assert [call["operation_id"] for call in model["matched_calls"]] == ["listOrders", "getOrder"]
    assert [call["path"] for call in model["unmatched_calls"]] == ["/telemetry"]
    first_page = model["pages"][0]
    assert [field["name"] for field in first_page["fields"]] == ["q"]
    assert first_page["api_calls"][0]["operation_id"] == "listOrders"


def test_analyze_without_spec_writes_flow_only_outputs(tmp_path: Path) -> None:
    capture_dir = tmp_path / "capture"
    CaptureStore.write(capture_dir, _capture())
    output_dir = tmp_path / "analysis"
    service = BraveBrowserCdpAnalyzeService(
        loader=SpecLoader(BraveBrowserCdpBindings()),
        builder=FlowBuilder(),
        writer=ScreenWriter(MermaidRenderer()),
    )
    summary = service.analyze(_settings(), capture_dir, output_dir, swagger=None)
    assert summary["spec_used"] is False
    assert summary["matched_calls"] == 0
    assert summary["unmatched_calls"] == 3
    assert (output_dir / "flow.mmd").read_text(encoding="utf-8").startswith("flowchart LR")
    assert (output_dir / "screens" / "orders.yaml").is_file()
    assert (output_dir / "screens" / "orders_id.yaml").is_file()


def test_extension_capability_fails_without_settings() -> None:
    extension = BraveBrowserCdpExtension()
    with pytest.raises(ValueError, match="missing"):
        extension._capability_analyze({"capture": "x", "output": "y"})


def test_recorder_wait_step_uses_playwright_timeout_so_events_are_delivered() -> None:
    waits: list[float] = []
    page = SimpleNamespace(wait_for_timeout=waits.append)
    recorder = BrowserRecorder("http://127.0.0.1:9222", 30, Path("unused"))
    recorder._playwright_error = RuntimeError
    recorder._run_step(page, FlowStep(number=1, action="wait", seconds=1.5))
    assert waits == [1500]
