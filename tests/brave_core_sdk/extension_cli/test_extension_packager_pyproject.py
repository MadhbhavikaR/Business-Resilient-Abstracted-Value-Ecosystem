"""Tests that the packager keeps pyproject.toml so declared dependencies survive packaging."""

from __future__ import annotations

import zipfile
from pathlib import Path

from brave_core_sdk.extension_cli.extension_packager import ExtensionPackager
from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder


def test_package_includes_pyproject_toml(tmp_path: Path) -> None:
    root = tmp_path / "my-extension"
    ExtensionScaffolder().scaffold(root)

    archive = ExtensionPackager().package(root)

    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
    assert "my-extension-1.0.0/pyproject.toml" in names
