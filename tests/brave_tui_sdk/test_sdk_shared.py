"""Tests for the owner-scoped ``sdk.shared`` namespace."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave.core.exceptions.shared_file_not_found_error import SharedFileNotFoundError
from brave.core.secrets.secret_store import SecretStore
from brave.core.shared_files.shared_file_store import SharedFileStore
from brave_tui_sdk.sdk_namespace_factory import build_tui_sdk_namespaces
from brave_tui_sdk.sdk_shared import TuiSdkShared


class _FakeRuntime:
    def __init__(self, store: SharedFileStore | None) -> None:
        self._store = store
        self.commands = object()

    def shared_file_store(self) -> SharedFileStore:
        if self._store is None:
            raise RuntimeError("shared file store is unavailable")
        return self._store


@pytest.fixture
def store(tmp_path: Path) -> SharedFileStore:
    cipher = SecretStore(path=tmp_path / "s.enc", master_key=b"k" * 32, allow_managed_key=False)
    return SharedFileStore(tmp_path / "shared", cipher)


def test_put_and_get_round_trip_for_bound_owner(store: SharedFileStore) -> None:
    shared = TuiSdkShared(_FakeRuntime(store), owner="lcap-sttm")
    shared.put("report.xlsx", b"rows")
    assert shared.get("report.xlsx") == b"rows"


def test_owner_cannot_read_another_owners_file(store: SharedFileStore) -> None:
    TuiSdkShared(_FakeRuntime(store), owner="owner-a").put("data.bin", b"a")
    with pytest.raises(SharedFileNotFoundError):
        TuiSdkShared(_FakeRuntime(store), owner="owner-b").get("data.bin")


def test_missing_owner_is_rejected(store: SharedFileStore) -> None:
    with pytest.raises(RuntimeError, match="extension owner"):
        TuiSdkShared(_FakeRuntime(store), owner=None).put("data.bin", b"x")


def test_unconfigured_store_fails_explicitly() -> None:
    shared = TuiSdkShared(_FakeRuntime(None), owner="lcap-sttm")
    with pytest.raises(RuntimeError, match="unavailable"):
        shared.get("data.bin")


def test_namespace_factory_exposes_shared(store: SharedFileStore) -> None:
    namespaces = build_tui_sdk_namespaces(_FakeRuntime(store), owner="lcap-sttm")
    assert isinstance(namespaces["shared"], TuiSdkShared)
