"""Tests for auth provider service module."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import ModuleType


class _StubOAuthClient:
    def __init__(
        self,
        http_client: object,
        secrets_store: object,
        section: dict[str, object],
    ) -> None:
        self.http_client = http_client
        self.secrets_store = secrets_store
        self.section = section


def _load_auth_provider_service_module():
    module_name = "auth_client"
    previous = sys.modules.get(module_name)

    auth_client_stub = ModuleType(module_name)
    auth_client_stub.OAuthClient = _StubOAuthClient
    sys.modules[module_name] = auth_client_stub

    module_path = (
        Path(__file__).resolve().parents[3]
        / "extensions"
        / "auth"
        / "src"
        / "services"
        / "auth_provider_service.py"
    )
    spec = importlib.util.spec_from_file_location("_auth_provider_service_test", module_path)
    if spec is None or spec.loader is None:
        raise AssertionError("Failed to load auth_provider_service module spec")

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous

    return module


_AUTH_PROVIDER_SERVICE_MODULE = _load_auth_provider_service_module()
AuthProviderService = _AUTH_PROVIDER_SERVICE_MODULE.AuthProviderService


class TestAuthProviderService:
    """Verify auth provider service composition helpers."""

    def test_inflate_dotted_builds_nested_mapping(self) -> None:
        flat = {
            "auth.providers.github.type": "oauth",
            "auth.providers.github.client_id": "abc",
            "auth.timeout": 30,
            "plain": "value",
        }

        result = AuthProviderService.inflate_dotted(flat)

        assert result["auth"]["providers"]["github"]["type"] == "oauth"
        assert result["auth"]["providers"]["github"]["client_id"] == "abc"
        assert result["auth"]["timeout"] == 30
        assert result["plain"] == "value"

    def test_build_client_requires_http_client_service(self) -> None:
        services = {"secrets.store": object()}

        try:
            AuthProviderService.build_client(services, {"name": "x"})
        except KeyError as error:
            assert str(error) == (
                "\"'auth' requires service 'http.client' (see required_capabilities)\""
            )
        else:
            raise AssertionError("Expected KeyError for missing http.client service")

    def test_build_client_requires_secrets_store_service(self) -> None:
        services = {"http.client": object()}

        try:
            AuthProviderService.build_client(services, {"name": "x"})
        except KeyError as error:
            assert str(error) == "\"'auth' requires service 'secrets.store'\""
        else:
            raise AssertionError("Expected KeyError for missing secrets.store service")

    def test_build_client_returns_oauth_client_with_expected_arguments(self) -> None:
        http_client = object()
        secrets_store = object()
        section = {"provider": "github"}

        result = AuthProviderService.build_client(
            {"http.client": http_client, "secrets.store": secrets_store},
            section,
        )

        assert isinstance(result, _StubOAuthClient)
        assert result.http_client is http_client
        assert result.secrets_store is secrets_store
        assert result.section is section
