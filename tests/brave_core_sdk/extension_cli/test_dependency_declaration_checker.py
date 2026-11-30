"""Tests for the pyproject.toml dependency declaration check."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.dependency_declaration_checker import (
    DependencyDeclarationChecker,
)
from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder


def _scaffold(tmp_path: Path) -> Path:
    root = tmp_path / "my-extension"
    ExtensionScaffolder().scaffold(root)
    return root


def _write_module(root: Path, body: str) -> None:
    (root / "src" / "my_extension" / "extra.py").write_text(body, encoding="utf-8")


def _set_dependencies(root: Path, value: str) -> None:
    pyproject = root / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace("dependencies = []", value),
        encoding="utf-8",
    )


def test_scaffold_declares_no_third_party_dependencies(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)

    assert DependencyDeclarationChecker().check(root) == []


def test_undeclared_import_is_an_error_naming_import_and_distribution(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(root, "import openpyxl\n")

    diagnostics = DependencyDeclarationChecker().check(root)

    assert len(diagnostics) == 1
    error = diagnostics[0]
    assert error.severity == "error"
    assert error.file == "pyproject.toml"
    assert "import 'openpyxl' in src/my_extension/extra.py" in error.message
    assert "'openpyxl'" in error.message
    assert '"openpyxl"' in error.fix


def test_declared_import_passes(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(root, "import openpyxl\n")
    _set_dependencies(root, 'dependencies = ["openpyxl>=3.1"]')

    assert DependencyDeclarationChecker().check(root) == []


def test_alias_maps_import_name_to_distribution(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(root, "import PIL\n")

    message = DependencyDeclarationChecker().check(root)[0].message

    assert "'pillow'" in message


def test_stdlib_local_and_runtime_imports_are_exempt(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(
        root,
        (
            "import json\n"
            "from my_extension import my_extension_cli_commands\n"
            "from brave_core_sdk import CliCommand\n"
        ),
    )

    assert DependencyDeclarationChecker().check(root) == []


def test_missing_pyproject_outside_extensions_folder_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "pyproject.toml").unlink()

    error = DependencyDeclarationChecker().check(root)[0]

    assert error.file == "pyproject.toml"
    assert "pyproject.toml is missing" in error.message
    assert "Create pyproject.toml" in error.fix


def test_missing_pyproject_with_third_party_import_outside_extensions_is_an_error(
    tmp_path: Path,
) -> None:
    root = _scaffold(tmp_path)
    (root / "pyproject.toml").unlink()
    _write_module(root, "import requests\n")

    error = DependencyDeclarationChecker().check(root)[0]

    assert error.file == "pyproject.toml"
    assert "pyproject.toml is missing" in error.message


def test_foundational_extension_needs_no_pyproject_and_skips_import_check(
    tmp_path: Path,
) -> None:
    root = tmp_path / "extensions" / "my-extension"
    ExtensionScaffolder().scaffold(root)
    (root / "pyproject.toml").unlink()
    _write_module(root, "import requests\nimport msal\n")

    assert DependencyDeclarationChecker().check(root) == []


def test_runtime_provided_imports_need_no_declaration(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(root, "import brave_core_sdk\nimport yaml\n")

    messages = [error.message for error in DependencyDeclarationChecker().check(root)]

    assert len(messages) == 1
    assert "'yaml'" in messages[0]


def test_invalid_requirement_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _set_dependencies(root, 'dependencies = ["not a valid==="]')

    error = DependencyDeclarationChecker().check(root)[0]

    assert error.field == "project.dependencies"
    assert "invalid dependency" in error.message
    assert error.fix


def test_syntax_error_in_source_is_reported_with_file(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    _write_module(root, "def broken(:\n")

    error = DependencyDeclarationChecker().check(root)[0]

    assert error.file == "src/my_extension/extra.py"
    assert "cannot parse file" in error.message
