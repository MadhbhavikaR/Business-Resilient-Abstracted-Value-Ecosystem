"""Shared auth service composition helpers."""

from __future__ import annotations

from auth_client import OAuthClient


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
    def build_client(context_services: object, section: dict[str, object]) -> OAuthClient:
        services = context_services or {}
        if "http.client" not in services:  # type: ignore[operator]
            raise KeyError("'auth' requires service 'http.client' (see required_capabilities)")
        if "secrets.store" not in services:  # type: ignore[operator]
            raise KeyError("'auth' requires service 'secrets.store'")
        http_client = services.get("http.client") if hasattr(services, "get") else None
        secrets_store = services.get("secrets.store") if hasattr(services, "get") else None
        return OAuthClient(http_client, secrets_store, section)
