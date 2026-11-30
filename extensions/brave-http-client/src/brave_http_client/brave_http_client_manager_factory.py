"""Builds the urllib3 connection manager for one route."""

from __future__ import annotations

import ssl
from urllib.parse import urlsplit

from urllib3 import PoolManager, ProxyManager
from urllib3.contrib.socks import SOCKSProxyManager


class HttpManagerFactory:
    """Create direct, HTTP proxy, or SOCKS proxy managers with the same pool limits."""

    def __init__(self, ssl_context: ssl.SSLContext) -> None:
        self._ssl_context = ssl_context

    def build(self, proxy_url: str | None, max_connections: int) -> PoolManager:
        pool_kwargs = {
            "maxsize": max_connections,
            "block": True,
            "ssl_context": self._ssl_context,
        }
        if proxy_url is None:
            return PoolManager(**pool_kwargs)
        scheme = urlsplit(proxy_url).scheme
        if scheme.startswith("socks"):
            return SOCKSProxyManager(proxy_url, **pool_kwargs)
        proxy_ssl_context = self._ssl_context if scheme == "https" else None
        return ProxyManager(proxy_url, proxy_ssl_context=proxy_ssl_context, **pool_kwargs)
