"""Tests for the extension scaffolder and its generated project layout."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError
from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder
from brave_core_sdk.extension_cli.sdk_range import default_sdk_range

from brave_core_sdk import SDK_VERSION


def test_plan_derives_package_and_class_names() -> None:
    plan = ExtensionScaffolder().plan("my-extension")

    assert plan.package == "my_extension"
    assert plan.class_name == "MyExtension"
    assert plan.version == "1.0.0"
    assert plan.sdk_range == ">=0.1,<0.2"


def test_plan_does_not_double_extension_suffix() -> None:
    plan = ExtensionScaffolder().plan("minimal-extension")

    assert plan.class_name == "MinimalExtension"


@pytest.mark.parametrize("name", ["", "My_Ext", "1ext", "has space"])
def test_plan_rejects_invalid_names(name: str) -> None:
    with pytest.raises(ExtensionCliError) as info:
        ExtensionScaffolder().plan(name)

    assert "invalid extension name" in str(info.value)
    assert info.value.fix


def test_scaffold_writes_required_layout(tmp_path: Path) -> None:
    target = tmp_path / "my-extension"

    written = ExtensionScaffolder().scaffold(target)

    names = {path.relative_to(target.resolve()).as_posix() for path in written}
    assert names == {
        "extension.yaml",
        "config.yaml",
        "pyproject.toml",
        "README.md",
        ".gitignore",
        "src/my_extension/__init__.py",
        "src/my_extension/my_extension_ext.py",
        "src/my_extension/my_extension_cli_commands.py",
        "src/my_extension_main_screen/__init__.py",
        "src/my_extension_main_screen/my_extension_main_screen_cli.py",
        "src/my_extension_main_screen/my_extension_main_screen_controller.py",
        "src/my_extension_main_screen/my_extension_main_screen_model.py",
        "src/my_extension_main_screen/my_extension_main_screen.bsml",
        "src/my_extension_main_screen/my_extension_main_screen.tcss",
        "src/my_extension_services/__init__.py",
        "src/my_extension_services/my_extension_default_service.py",
        "tests/__init__.py",
        "tests/test_my_extension.py",
        "resources/help/README.md",
    }
    manifest = (target / "extension.yaml").read_text(encoding="utf-8")
    assert "name: my-extension" in manifest
    assert "entry_point: my_extension.my_extension_ext:MyExtension" in manifest
    assert f'sdk: "{ExtensionScaffolder().plan("x").sdk_range}"' in manifest


def test_scaffold_rejects_non_empty_directory(tmp_path: Path) -> None:
    (tmp_path / "keep.txt").write_text("x", encoding="utf-8")

    with pytest.raises(ExtensionCliError) as info:
        ExtensionScaffolder().scaffold(tmp_path)

    assert "not empty" in str(info.value)
    assert (tmp_path / "keep.txt").exists()


def test_scaffold_uses_sdk_version_for_range(tmp_path: Path) -> None:
    scaffolder = ExtensionScaffolder(sdk_version="2.3.0")

    scaffolder.scaffold(tmp_path / "ext")

    manifest = (tmp_path / "ext" / "extension.yaml").read_text(encoding="utf-8")
    assert 'sdk: ">=2.3,<3.0"' in manifest


def test_default_sdk_range_matches_installed_sdk() -> None:
    assert ExtensionScaffolder().plan("x").sdk_range == default_sdk_range(SDK_VERSION)


def test_scaffold_derives_name_from_directory(tmp_path: Path) -> None:
    ExtensionScaffolder().scaffold(tmp_path / "My_Tool")

    manifest = (tmp_path / "My_Tool" / "extension.yaml").read_text(encoding="utf-8")
    assert "name: my-tool" in manifest
