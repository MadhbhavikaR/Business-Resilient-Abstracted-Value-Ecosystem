"""Shared auth service composition helpers."""

from __future__ import annotations

from brave_auth.brave_auth_client import OAuthClient
from brave_auth.brave_auth_ui_port import AuthUiPort


class AuthProviderService:
    """Builds and validates the auth provider service."""

    @staticmethod
    def inflate_dotted(flat: dict[str, object]) -> dict[str, object]:
        nested: dict[str, object] = {}
        for key, value in flat.items():
            cursor = nested
            parts = str(key).split(".")
            for part in parts[:-1]:
                child = cursor.get(part)
                if not isinstance(child, dict):
                    child = {}
                    cursor[part] = child
                cursor = child
            cursor[parts[-1]] = value
        return nested

    @staticmethod
    def build_client(
        context_services: object,
        section: dict[str, object],
        ui: AuthUiPort,
    ) -> OAuthClient:
        services = context_services or {}
        if "http.client" not in services:  # type: ignore[operator]
            raise KeyError("'auth' requires service 'http.client' (see required_capabilities)")
        if "secrets.store" not in services:  # type: ignore[operator]
            raise KeyError("'auth' requires service 'secrets.store'")
        http_client = services.get("http.client")  # type: ignore[attr-defined]
        secrets_store = services.get("secrets.store")  # type: ignore[attr-defined]
        return OAuthClient(http_client, secrets_store, section, ui=ui)
