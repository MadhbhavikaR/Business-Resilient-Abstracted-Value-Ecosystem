"""Tests for SessionSecretStore timeout lock behavior."""

from __future__ import annotations

from pathlib import Path

import pytest

import brave.core.secrets.session_secret_store as session_secret_store_module
from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.secrets import SessionSecretStore


def _store(tmp_path: Path) -> SessionSecretStore:
    store = SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=False)
    store.unlock("secret", confirm_master_key="secret")
    return store


def test_session_timeout_locks_store_after_expiry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = _store(tmp_path)
    now = 1_000.0
    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now)
    store.configure_session_timeout(120.0)

    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now + 121.0)

    assert store.unlocked is False
    with pytest.raises(InvalidSecretStoreError):
        store.get("any")


def test_session_extend_refreshes_expiry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = _store(tmp_path)
    now = 2_000.0
    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now)
    store.configure_session_timeout(120.0)

    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now + 100.0)
    store.extend_session()

    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now + 210.0)
    assert store.unlocked is True
    assert store.seconds_until_lock() == pytest.approx(10.0, abs=0.01)


def test_lock_clears_session_immediately(tmp_path: Path):
    store = _store(tmp_path)

    store.lock()

    assert store.unlocked is False
    with pytest.raises(InvalidSecretStoreError):
        store.get("missing")


def test_managed_key_store_never_auto_locks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=True)
    now = 1_000.0
    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now)
    store.configure_session_timeout(120.0)

    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now + 3_600.0)

    assert store.unlocked is True
    assert store.seconds_until_lock() is None


def test_first_time_setup_starts_auto_lock_timer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    store = SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=False)
    store.configure_session_timeout(120.0)
    now = 2_000.0
    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now)
    store.unlock("secret", confirm_master_key="secret")

    assert store.seconds_until_lock() == pytest.approx(120.0)

    monkeypatch.setattr(session_secret_store_module.time, "time", lambda: now + 121.0)
    assert store.unlocked is False
