"""One pooled connection manager with its usage counters."""

from __future__ import annotations

from urllib3 import PoolManager


class HttpPoolEntry:
    """Track the active leases and the last use of one manager."""

    def __init__(self, manager: PoolManager, now: float) -> None:
        self.manager = manager
        self.active = 0
        self.last_used = now

    def acquire(self, now: float) -> None:
        self.active += 1
        self.last_used = now

    def release(self, now: float) -> None:
        self.active -= 1
        self.last_used = now

    def is_idle_since(self, now: float, idle_timeout_seconds: float) -> bool:
        return self.active == 0 and now - self.last_used >= idle_timeout_seconds
