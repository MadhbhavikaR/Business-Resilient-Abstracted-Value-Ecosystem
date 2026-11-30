"""Tests for the persisted installed extension name registry."""

from __future__ import annotations

from pathlib import Path

import pytest
from brave_core_sdk import ExtensionNameRegistry


def test_names_is_empty_when_file_is_absent(tmp_path: Path) -> None:
    registry = ExtensionNameRegistry(tmp_path / "extension-names.json")
    assert registry.names() == ()


def test_add_persists_name_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "extension-names.json"
    ExtensionNameRegistry(path).add("brave-proxy")
    assert ExtensionNameRegistry(path).names() == ("brave-proxy",)


def test_add_twice_keeps_one_entry(tmp_path: Path) -> None:
    registry = ExtensionNameRegistry(tmp_path / "extension-names.json")
    registry.add("brave-auth")
    registry.add("brave-auth")
    assert registry.names() == ("brave-auth",)


def test_remove_drops_only_the_named_extension(tmp_path: Path) -> None:
    registry = ExtensionNameRegistry(tmp_path / "extension-names.json")
    registry.add("brave-auth")
    registry.add("brave-proxy")
    registry.remove("brave-auth")
    assert registry.names() == ("brave-proxy",)


def test_remove_unknown_name_is_a_no_op(tmp_path: Path) -> None:
    path = tmp_path / "extension-names.json"
    registry = ExtensionNameRegistry(path)
    registry.remove("never-installed")
    assert not path.exists()


def test_add_rejects_name_with_path_separator(tmp_path: Path) -> None:
    registry = ExtensionNameRegistry(tmp_path / "extension-names.json")
    with pytest.raises(ValueError, match="fix:"):
        registry.add("../escape")


def test_names_rejects_corrupt_file(tmp_path: Path) -> None:
    path = tmp_path / "extension-names.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(RuntimeError, match="fix:"):
        ExtensionNameRegistry(path).names()
