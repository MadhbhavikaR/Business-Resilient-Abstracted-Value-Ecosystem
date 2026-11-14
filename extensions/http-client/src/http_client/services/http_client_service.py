"""Shared HTTP client service configuration helpers."""

from __future__ import annotations

from http_client.http_client_http_client import HttpClient


class HttpClientService:
    """Builds configured HTTP client instances from extension config."""

    @staticmethod
    def coerce_bool(value: object, default: bool) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off"}:
                return False
        raise ValueError(f"verify_ssl must be boolean-like, got {value!r}")

    @classmethod
    def from_config(cls, section: dict[str, object]) -> HttpClient:
        base_url = str(section.get("base_url") or "")
        timeout = float(section.get("timeout", 10.0))
        verify_ssl = cls.coerce_bool(section.get("verify_ssl"), default=True)
        return HttpClient(base_url=base_url, timeout=timeout, verify_ssl=verify_ssl)
