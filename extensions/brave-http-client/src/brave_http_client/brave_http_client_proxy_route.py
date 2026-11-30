"""Chooses the proxy URL for one request from the brave-proxy payload."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

from brave_http_client.brave_http_client_http_connection_error import HttpConnectionError


class HttpProxyRoute:
    """Resolve the proxy for a target URL. Return None to connect directly."""

    @staticmethod
    def resolve(target_url: str, payload: Mapping[str, Any] | None) -> str | None:
        if payload is None or not payload.get("proxied"):
            return None
        env = payload.get("env") or {}
        target = urlsplit(target_url)
        if HttpProxyRoute._bypassed(target.hostname or "", str(env.get("NO_PROXY") or "")):
            return None
        variable = "HTTPS_PROXY" if target.scheme == "https" else "HTTP_PROXY"
        proxy_url = str(env.get(variable) or "").strip()
        if not proxy_url:
            raise HttpConnectionError(
                f"{variable} is empty for a proxied caller, so {target_url} cannot be sent. "
                "fix: set extensions.brave-proxy.proxy_url"
            )
        return proxy_url

    @staticmethod
    def _bypassed(host: str, no_proxy: str) -> bool:
        host = host.lower()
        for entry in no_proxy.split(","):
            pattern = entry.strip().lower().lstrip(".")
            if not pattern:
                continue
            if pattern == "*" or host == pattern or host.endswith(f".{pattern}"):
                return True
        return False
