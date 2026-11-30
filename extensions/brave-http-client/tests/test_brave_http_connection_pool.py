"""Tests for connection manager reuse and idle eviction in the brave-http-client pool."""

from urllib3 import PoolManager

from brave_http_client.brave_http_client_connection_pool import HttpConnectionPool
from brave_http_client.brave_http_client_pool_key import HttpPoolKey
from brave_http_client.brave_http_client_pool_settings import HttpPoolSettings


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _key(caller: str = "brave_auth") -> HttpPoolKey:
    return HttpPoolKey(caller=caller, proxy_url=None, verify_ssl=True, max_connections=10)


def test_enabled_pool_reuses_manager_for_same_key():
    pool = HttpConnectionPool(clock=_Clock())
    settings = HttpPoolSettings(enabled=True, max_connections=10, idle_timeout_seconds=60.0)
    built: list[PoolManager] = []

    def factory() -> PoolManager:
        manager = PoolManager(maxsize=10, block=True)
        built.append(manager)
        return manager

    with pool.lease(_key(), settings, factory) as first:
        pass
    with pool.lease(_key(), settings, factory) as second:
        pass

    assert first is second
    assert len(built) == 1


def test_disabled_pool_builds_and_closes_manager_per_request():
    pool = HttpConnectionPool(clock=_Clock())
    settings = HttpPoolSettings(enabled=False, max_connections=10, idle_timeout_seconds=60.0)
    built: list[PoolManager] = []

    def factory() -> PoolManager:
        manager = PoolManager(maxsize=10, block=True)
        built.append(manager)
        return manager

    with pool.lease(_key(), settings, factory):
        pass
    with pool.lease(_key(), settings, factory):
        pass

    assert len(built) == 2
    assert built[0] is not built[1]


def test_idle_manager_is_evicted_after_timeout():
    clock = _Clock()
    pool = HttpConnectionPool(clock=clock)
    settings = HttpPoolSettings(enabled=True, max_connections=10, idle_timeout_seconds=30.0)
    built: list[PoolManager] = []

    def factory() -> PoolManager:
        manager = PoolManager(maxsize=10, block=True)
        built.append(manager)
        return manager

    with pool.lease(_key(), settings, factory):
        pass
    clock.now = 31.0
    with pool.lease(_key(), settings, factory):
        pass

    assert len(built) == 2
