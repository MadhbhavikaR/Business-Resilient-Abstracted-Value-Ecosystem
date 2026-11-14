"""Tests for the top-level package namespace rule."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.package_namespace_checker import PackageNamespaceChecker


def test_generic_folder_without_init_is_flagged(tmp_path: Path) -> None:
    services = tmp_path / "src" / "services"
    services.mkdir(parents=True)
    (services / "main.py").write_text("")

    diagnostics = PackageNamespaceChecker().check(tmp_path, "seed-ext")

    assert [d.file for d in diagnostics] == ["src/services"]
    assert "'services'" in diagnostics[0].message
    assert "seed_ext" in diagnostics[0].fix


def test_prefixed_folder_without_init_is_accepted(tmp_path: Path) -> None:
    (tmp_path / "src" / "seed_ext_core").mkdir(parents=True)

    assert PackageNamespaceChecker().check(tmp_path, "seed-ext") == []


def test_generic_top_level_module_is_flagged(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "utils.py").write_text("")

    diagnostics = PackageNamespaceChecker().check(tmp_path, "seed-ext")

    assert [d.file for d in diagnostics] == ["src/utils.py"]


def test_hidden_and_dunder_entries_are_ignored(tmp_path: Path) -> None:
    src = tmp_path / "src"
    (src / "__pycache__").mkdir(parents=True)
    (src / ".hidden").mkdir()

    assert PackageNamespaceChecker().check(tmp_path, "seed-ext") == []
