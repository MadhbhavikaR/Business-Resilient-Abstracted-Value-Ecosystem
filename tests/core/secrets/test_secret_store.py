"""Tests for the encrypted SecretStore."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.exceptions.secret_not_found_error import SecretNotFoundError
from brave.core.secrets.home_path import BRAVE_HOME_ENV, brave_home
from brave.core.secrets.secret_store import SecretStore


@pytest.fixture(autouse=True)
def _no_real_brave_home(monkeypatch):
    monkeypatch.delenv(BRAVE_HOME_ENV, raising=False)


def test_roundtrip_and_persistence(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    store = SecretStore(path=path)
    store.set("access_token", "abc123")
    store.set("refresh_token", "xyz789")

    reloaded = SecretStore(path=path)
    assert reloaded.get("access_token") == "abc123"
    assert reloaded.get("refresh_token") == "xyz789"
    assert reloaded.names == ("access_token", "refresh_token")
    assert len(reloaded) == 2
    assert "access_token" in reloaded and "missing" not in reloaded


def test_managed_key_file_created_securely(tmp_path: Path) -> None:
    store = SecretStore(path=tmp_path / "nested" / "secrets.enc")
    key_file = tmp_path / "nested" / "secrets.key"

    assert key_file.is_file() and len(key_file.read_bytes()) == 32
    assert oct(key_file.stat().st_mode & 0o777) == "0o600"
    assert oct(tmp_path.joinpath("nested").stat().st_mode & 0o777) == "0o700"
    store.set("t", "v")
    assert oct(store.path.stat().st_mode & 0o777) == "0o600"


def test_payload_is_encrypted_at_rest(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    SecretStore(path=path).set("token", "supersecret")

    raw = path.read_bytes()
    assert b"supersecret" not in raw and b"token" not in raw


def test_missing_secret_raises_typed_error(tmp_path: Path) -> None:
    store = SecretStore(path=tmp_path / "secrets.enc")
    with pytest.raises(SecretNotFoundError):
        store.get("nope")


def test_name_and_value_validation(tmp_path: Path) -> None:
    store = SecretStore(path=tmp_path / "secrets.enc")
    with pytest.raises(ValueError):
        store.set("", "v")
    with pytest.raises(TypeError):
        store.set("k", 42)


def test_explicit_master_key_and_wrong_key_rejected(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    SecretStore(path=path, master_key=b"key-one").set("t", "v")

    assert SecretStore(path=path, master_key=b"key-one").get("t") == "v"
    with pytest.raises(InvalidSecretStoreError):
        SecretStore(path=path, master_key=b"key-two")


def test_corrupted_file_raises_typed_error(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    store = SecretStore(path=path)
    store.set("t", "v")

    blob = bytearray(path.read_bytes())
    blob[-1] ^= 0xFF
    path.write_bytes(bytes(blob))
    with pytest.raises(InvalidSecretStoreError):
        SecretStore(path=path, master_key=None)


def test_truncated_file_raises_typed_error(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    path.write_bytes(b"BRAVESEC1short")
    with pytest.raises(InvalidSecretStoreError):
        SecretStore(path=path, master_key=b"k")


def test_empty_master_key_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        SecretStore(path=tmp_path / "secrets.enc", master_key=b"")


def test_default_path_uses_brave_home_env(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv(BRAVE_HOME_ENV, str(tmp_path))

    store = SecretStore()
    assert store.path == brave_home(os.environ) / "secrets.enc"


def test_delete_removes_and_persists(tmp_path: Path) -> None:
    path = tmp_path / "secrets.enc"
    store = SecretStore(path=path)
    store.set("a", "1")
    store.set("b", "2")

    store.delete("a")
    assert store.names == ("b",) and len(store) == 1
    with pytest.raises(SecretNotFoundError):
        store.get("a")
    assert SecretStore(path=path).names == ("b",)


def test_delete_missing_raises(tmp_path: Path) -> None:
    store = SecretStore(path=tmp_path / "secrets.enc")
    with pytest.raises(SecretNotFoundError):
        store.delete("nope")
