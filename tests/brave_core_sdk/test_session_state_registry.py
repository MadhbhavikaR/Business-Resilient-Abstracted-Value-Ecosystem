"""Tests for the framework session state registry."""

from __future__ import annotations

from pathlib import Path

import pytest
from brave_core_sdk import SessionStateRegistry, default_session_state_registry
from doubles.brave_core_sdk.provider import Provider


def test_register_rejects_empty_key() -> None:
    registry = SessionStateRegistry()
    with pytest.raises(ValueError, match="key"):
        registry.register(Provider(""))


def test_register_same_key_replaces_provider() -> None:
    registry = SessionStateRegistry()
    registry.register(Provider("a", state={"v": 1}))
    registry.register(Provider("a", state={"v": 2}))

    assert registry.keys() == ["a"]
    assert registry.capture() == {"a": {"v": 2}}


def test_capture_skips_providers_returning_none() -> None:
    registry = SessionStateRegistry()
    registry.register(Provider("a", state={"v": 1}))
    registry.register(Provider("b", state=None))

    assert registry.capture() == {"a": {"v": 1}}


def test_working_directory_uses_first_non_empty_in_registration_order() -> None:
    registry = SessionStateRegistry()
    registry.register(Provider("a", cwd=None))
    registry.register(Provider("b", cwd="/work"))
    registry.register(Provider("c", cwd="/other"))

    assert registry.working_directory() == "/work"


def test_restore_returns_failed_keys_and_passes_each_slice(tmp_path: Path) -> None:
    ok = Provider("ok", restore_ok=True)
    bad = Provider("bad", restore_ok=False)
    registry = SessionStateRegistry()
    registry.register(ok)
    registry.register(bad)

    failed = registry.restore({"ok": {"x": 1}, "bad": {"y": 2}}, str(tmp_path))

    assert failed == ["bad"]
    assert ok.restored == [{"x": 1}]
    assert bad.restored == [{"y": 2}]


def test_restore_ignores_slices_without_provider() -> None:
    registry = SessionStateRegistry()

    assert registry.restore({"unknown": {}}, None) == []


def test_default_registry_is_a_shared_singleton() -> None:
    assert default_session_state_registry() is default_session_state_registry()
