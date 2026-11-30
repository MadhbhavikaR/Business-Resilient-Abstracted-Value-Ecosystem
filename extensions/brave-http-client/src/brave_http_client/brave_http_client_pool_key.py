"""Identity of one pooled connection manager."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HttpPoolKey:
    """One manager serves one caller, one route, and one TLS mode."""

    caller: str
    proxy_url: str | None
    verify_ssl: bool
    max_connections: int
