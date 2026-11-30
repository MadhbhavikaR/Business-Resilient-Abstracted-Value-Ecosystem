"""Keeps connection managers per caller and route, and evicts idle ones."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from urllib3 import PoolManager

from brave_http_client.brave_http_client_pool_entry import HttpPoolEntry
from brave_http_client.brave_http_client_pool_key import HttpPoolKey
from brave_http_client.brave_http_client_pool_settings import HttpPoolSettings


class HttpConnectionPool:
    """Lease connection managers to requests.

    A manager with an active lease is never evicted. A disabled pool builds
    a manager for each request and closes it when the request ends.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: dict[HttpPoolKey, HttpPoolEntry] = {}

    @contextmanager
    def lease(
        self,
        key: HttpPoolKey,
        settings: HttpPoolSettings,
        factory: Callable[[], PoolManager],
    ) -> Iterator[PoolManager]:
        if not settings.enabled:
            manager = factory()
            try:
                yield manager
            finally:
                manager.clear()
            return
        entry = self._acquire(key, settings, factory)
        try:
            yield entry.manager
        finally:
            with self._lock:
                entry.release(self._clock())

    def _acquire(
        self,
        key: HttpPoolKey,
        settings: HttpPoolSettings,
        factory: Callable[[], PoolManager],
    ) -> HttpPoolEntry:
        with self._lock:
            now = self._clock()
            evicted = self._evict_idle(now, settings.idle_timeout_seconds)
            entry = self._entries.get(key)
            if entry is None:
                entry = HttpPoolEntry(factory(), now)
                self._entries[key] = entry
            entry.acquire(now)
        for manager in evicted:
            manager.clear()
        return entry

    def _evict_idle(self, now: float, idle_timeout_seconds: float) -> list[PoolManager]:
        idle_keys = [
            key for key, entry in self._entries.items() if entry.is_idle_since(now, idle_timeout_seconds)
        ]
        return [self._entries.pop(key).manager for key in idle_keys]
