"""Tests for the extension packager: validation gate and archive contents."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.extension_packager import ExtensionPackager
from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder


def _scaffold(tmp_path: Path) -> Path:
    root = tmp_path / "my-extension"
    ExtensionScaffolder().scaffold(root)
    return root


def test_package_writes_zip_with_versioned_prefix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)

    archive = ExtensionPackager().package(root)

    assert archive == root / "dist" / "my-extension-1.0.0.zip"
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
    assert "my-extension-1.0.0/extension.yaml" in names
    assert "my-extension-1.0.0/src/my_extension/my_extension_ext.py" in names
    assert "my-extension-1.0.0/src/my_extension_main_screen/my_extension_main_screen_controller.py" in names
    assert "my-extension-1.0.0/resources/help/README.md" in names


def test_package_excludes_caches_and_bytecode(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    cache = root / "src" / "my_extension" / "__pycache__"
    cache.mkdir()
    (cache / "extension.cpython-312.pyc").write_bytes(b"x")
    (root / "src" / "my_extension" / "stale.pyc").write_bytes(b"x")

    archive = ExtensionPackager().package(root)

    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
    assert not [name for name in names if name.endswith(".pyc") or "__pycache__" in name]


def test_package_refuses_invalid_project(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "resources" / "help" / "README.md").unlink()

    with pytest.raises(ExtensionCliError) as info:
        ExtensionPackager().package(root)

    assert "package was not built" in str(info.value)
    assert not (root / "dist").exists()
