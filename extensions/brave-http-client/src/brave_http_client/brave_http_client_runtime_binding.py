"""Reads per-caller pool settings and proxy routes from the running engine."""

from __future__ import annotations

from typing import Any

from brave_http_client.brave_http_client_http_connection_error import HttpConnectionError
from brave_http_client.brave_http_client_pool_settings import HttpPoolSettings
from brave_http_client.brave_http_client_proxy_route import HttpProxyRoute


class HttpRuntimeBinding:
    """Holds the engine config and services that the HTTP client reads per request.

    Before ``bind`` runs, every caller gets default pool settings and a direct route.
    """

    def __init__(self) -> None:
        self._config: Any = None
        self._services: Any = None

    def bind(self, config: Any, services: Any) -> None:
        self._config = config
        self._services = services

    def pool_settings(self, caller: str) -> HttpPoolSettings:
        if self._config is None:
            return HttpPoolSettings()
        return HttpPoolSettings.from_section(self._config.section(f"extensions.{caller}"))

    def proxy_url(self, caller: str, target_url: str) -> str | None:
        return HttpProxyRoute.resolve(target_url, self._proxy_payload(caller))

    def _proxy_payload(self, caller: str) -> dict[str, Any] | None:
        if self._services is None or "proxy.env" not in self._services:
            return None
        lookup = self._services.get("proxy.env")
        try:
            return lookup({"extension": caller})
        except ValueError as exc:
            raise HttpConnectionError(f"proxy for caller '{caller}' is not usable: {exc}") from exc
