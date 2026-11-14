"""Tests for the encrypted shared file folder."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from brave.core.exceptions.invalid_secret_store_error import InvalidSecretStoreError
from brave.core.exceptions.shared_file_not_found_error import SharedFileNotFoundError
from brave.core.secrets.secret_store import SecretStore
from brave.core.secrets.session_secret_store import SessionSecretStore
from brave.core.shared_files.shared_file_cleanup_worker import SharedFileCleanupWorker
from brave.core.shared_files.shared_file_name import SharedFileName
from brave.core.shared_files.shared_file_store import SharedFileStore
from doubles.core.shared_files.clock import Clock

KEY_A = b"a" * 32
KEY_B = b"b" * 32


@pytest.fixture
def clock() -> Clock:
    return Clock(1_000_000.0)


@pytest.fixture
def cipher(tmp_path: Path) -> SecretStore:
    return SecretStore(path=tmp_path / "secrets.enc", master_key=KEY_A, allow_managed_key=False)


@pytest.fixture
def store(tmp_path: Path, cipher: SecretStore, clock: Clock) -> SharedFileStore:
    return SharedFileStore(tmp_path / "shared", cipher, clock=clock)


def test_put_then_latest_round_trips_plaintext(store: SharedFileStore) -> None:
    store.put("lcap-sttm", "report.xlsx", b"hello")
    assert store.latest("lcap-sttm", "report.xlsx") == b"hello"


def test_stored_bytes_are_encrypted(store: SharedFileStore) -> None:
    path = store.put("lcap-sttm", "report.xlsx", b"plain-marker-text")
    assert b"plain-marker-text" not in path.read_bytes()


def test_wrong_master_key_cannot_read(tmp_path: Path, clock: Clock) -> None:
    writer = SharedFileStore(
        tmp_path / "shared",
        SecretStore(path=tmp_path / "a.enc", master_key=KEY_A, allow_managed_key=False),
        clock=clock,
    )
    writer.put("lcap-sttm", "report.xlsx", b"data")
    reader = SharedFileStore(
        tmp_path / "shared",
        SecretStore(path=tmp_path / "b.enc", master_key=KEY_B, allow_managed_key=False),
        clock=clock,
    )
    with pytest.raises(InvalidSecretStoreError):
        reader.latest("lcap-sttm", "report.xlsx")


def test_blob_cannot_be_moved_to_another_owner(store: SharedFileStore) -> None:
    path = store.put("owner-a", "data.bin", b"secret")
    other_dir = store.root / "owner-b"
    other_dir.mkdir()
    (other_dir / path.name).write_bytes(path.read_bytes())
    with pytest.raises(InvalidSecretStoreError):
        store.latest("owner-b", "data.bin")


def test_put_never_overwrites_and_latest_returns_newest(store: SharedFileStore) -> None:
    first = store.put("lcap-sttm", "report.xlsx", b"v1")
    second = store.put("lcap-sttm", "report.xlsx", b"v2")
    assert first != second
    assert store.latest("lcap-sttm", "report.xlsx") == b"v2"


def test_same_second_writes_get_distinct_epochs(store: SharedFileStore) -> None:
    names = {store.put("lcap-sttm", "report.xlsx", bytes([i])).name for i in range(3)}
    assert len(names) == 3
    assert all(name.endswith(".bsf") for name in names)


def test_file_name_is_versioned_with_epoch(store: SharedFileStore, clock: Clock) -> None:
    path = store.put("lcap-sttm", "report.xlsx", b"x")
    assert path.name == f"report.xlsx.{int(clock.now)}.bsf"


def test_folder_and_file_permissions_are_owner_only(store: SharedFileStore) -> None:
    path = store.put("lcap-sttm", "report.xlsx", b"x")
    assert stat.S_IMODE(os.stat(store.root).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(path.parent).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600


def test_owners_are_isolated(store: SharedFileStore) -> None:
    store.put("owner-a", "data.bin", b"a-data")
    with pytest.raises(SharedFileNotFoundError):
        store.latest("owner-b", "data.bin")


def test_missing_name_raises_not_found(store: SharedFileStore) -> None:
    with pytest.raises(SharedFileNotFoundError):
        store.latest("lcap-sttm", "absent.xlsx")


@pytest.mark.parametrize("bad", ["../escape.xlsx", "a/b.xlsx", "..", "", ".hidden/x"])
def test_path_traversal_names_are_rejected(store: SharedFileStore, bad: str) -> None:
    with pytest.raises(ValueError):
        store.put("lcap-sttm", bad, b"x")


@pytest.mark.parametrize("bad", ["../other", "Upper", "a/b", "", "x" * 65])
def test_invalid_owner_is_rejected(store: SharedFileStore, bad: str) -> None:
    with pytest.raises(ValueError):
        store.put(bad, "report.xlsx", b"x")


def test_purge_removes_only_expired_versions(store: SharedFileStore, clock: Clock) -> None:
    store.put("lcap-sttm", "old.xlsx", b"old")
    clock.now += 1000
    store.put("lcap-sttm", "new.xlsx", b"new")
    clock.now += 100
    assert store.purge_expired(ttl_seconds=600) == 1
    with pytest.raises(SharedFileNotFoundError):
        store.latest("lcap-sttm", "old.xlsx")
    assert store.latest("lcap-sttm", "new.xlsx") == b"new"


def test_purge_on_missing_root_is_noop(tmp_path: Path, cipher: SecretStore, clock: Clock) -> None:
    store = SharedFileStore(tmp_path / "absent", cipher, clock=clock)
    assert store.purge_expired(ttl_seconds=10) == 0


def test_large_file_triggers_warning_callback(tmp_path: Path, cipher: SecretStore, clock: Clock) -> None:
    seen: list[tuple[str, str, int]] = []
    store = SharedFileStore(
        tmp_path / "shared",
        cipher,
        clock=clock,
        large_file_bytes=10,
        on_large_file=lambda owner, name, size: seen.append((owner, name, size)),
    )
    store.put("lcap-sttm", "big.bin", b"x" * 11)
    store.put("lcap-sttm", "small.bin", b"x" * 10)
    assert seen == [("lcap-sttm", "big.bin", 11)]


def test_locked_store_fails_explicitly(tmp_path: Path, clock: Clock) -> None:
    locked = SessionSecretStore(path=tmp_path / "secrets.enc", allow_managed_key=False)
    store = SharedFileStore(tmp_path / "shared", locked, clock=clock)
    with pytest.raises(InvalidSecretStoreError):
        store.put("lcap-sttm", "report.xlsx", b"x")


def test_cleanup_worker_sweep_once_purges(store: SharedFileStore, clock: Clock) -> None:
    store.put("lcap-sttm", "old.xlsx", b"old")
    clock.now += 500
    worker = SharedFileCleanupWorker(store, ttl_seconds=100, interval_seconds=0.01)
    assert worker.sweep_once() == 1


def test_cleanup_worker_thread_starts_and_stops(store: SharedFileStore) -> None:
    worker = SharedFileCleanupWorker(store, ttl_seconds=100, interval_seconds=0.01)
    worker.start()
    worker.start()
    worker.stop()


def test_name_parse_round_trip() -> None:
    file_name = SharedFileName.versioned("report.xlsx", 42)
    assert file_name == "report.xlsx.42.bsf"
    assert SharedFileName.parse(file_name) == ("report.xlsx", 42)
    assert SharedFileName.parse("report.xlsx") is None
