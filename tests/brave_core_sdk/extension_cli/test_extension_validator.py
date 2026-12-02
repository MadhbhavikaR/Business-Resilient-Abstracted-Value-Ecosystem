"""Tests for project validation: manifest, SDK range, entry point, and layout."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.extension_scaffolder import ExtensionScaffolder
from brave_core_sdk.extension_cli.extension_validator import ExtensionValidator


def _scaffold(tmp_path: Path) -> Path:
    root = tmp_path / "my-extension"
    ExtensionScaffolder().scaffold(root)
    return root


def _messages(root: Path) -> list[tuple[str, str, str]]:
    result = ExtensionValidator().validate(root)
    return [(item.severity, item.field, item.message) for item in result.diagnostics]


def test_scaffolded_project_is_valid(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)

    result = ExtensionValidator().validate(root)

    assert result.is_valid
    assert result.diagnostics == []


def test_missing_manifest_reports_fix(tmp_path: Path) -> None:
    result = ExtensionValidator().validate(tmp_path)

    assert not result.is_valid
    assert "no extension manifest found" in result.errors[0].message
    assert "brave-core-sdk extension init" in result.errors[0].fix


def test_malformed_config_yaml_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "config.yaml").write_text("greeting: [unclosed\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    error = result.errors[0]
    assert error.file == "config.yaml"
    assert "not valid YAML" in error.message
    assert "Fix the syntax in config.yaml" in error.fix


def test_invalid_config_key_is_reported_with_file_and_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "config.yaml").write_text("bad key: 1\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    error = result.errors[0]
    assert error.file == "config.yaml"
    assert error.field == "bad key"
    assert "Remove spaces" in error.fix


def test_wrong_sdk_range_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    manifest = root / "extension.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace('sdk: ">=0.2,<0.3"', 'sdk: ">=5.0,<6.0"'),
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    error = result.errors[0]
    assert error.field == "sdk"
    assert "does not satisfy" in error.message
    assert ">=0.2,<0.3" in error.fix


def test_missing_sdk_range_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    manifest = root / "extension.yaml"
    lines = [line for line in manifest.read_text(encoding="utf-8").splitlines() if "sdk:" not in line]
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert [item.field for item in result.errors] == ["sdk"]


def test_unknown_manifest_field_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    manifest = root / "extension.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8") + "entrypoint: src/main.py\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert any(item.field == "entrypoint" and "unknown" in item.message for item in result.errors)


def test_generic_top_level_package_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    generic = root / "src" / "services"
    generic.mkdir()
    (generic / "__init__.py").write_text("", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    error = next(item for item in result.errors if "services" in item.message)
    assert error.file == "src/services"
    assert "'my_extension'" in error.fix


def test_missing_module_is_an_error_naming_the_expected_file(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    manifest = root / "extension.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            "entry_point: my_extension.my_extension_ext:MyExtension",
            "entry_point: other_pkg.main:Thing",
        ),
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    error = result.errors[0]
    assert error.field == "entry_point"
    assert "other_pkg.main" in error.message
    assert "src/other_pkg/main.py" in error.fix


def test_missing_class_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    manifest = root / "extension.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace("MyExtension", "NoSuchClass"),
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert any("class 'NoSuchClass' is not defined" in item.message for item in result.errors)


def test_module_package_entry_point_resolves_to_init(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "src" / "my_extension" / "my_extension_ext.py").rename(
        root / "src" / "my_extension" / "__init__.py"
    )
    manifest = root / "extension.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            "my_extension.my_extension_ext:",
            "my_extension:",
        ),
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    assert result.is_valid


def test_syntax_error_in_entry_module_is_reported(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "src" / "my_extension" / "my_extension_ext.py").write_text(
        "class Broken(:\n",
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert "syntax error" in result.errors[0].message
    assert result.errors[0].file.endswith("my_extension_ext.py")


def test_missing_help_index_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "resources" / "help" / "README.md").unlink()

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert any(item.file == "resources/help/README.md" for item in result.errors)


def test_generic_services_folder_is_rejected_and_prefixed_one_is_allowed(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    assert ExtensionValidator().validate(root).is_valid

    (root / "src" / "services").mkdir()
    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert any(item.file == "src/services" for item in result.errors)


def test_missing_tests_directory_is_an_error(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "tests" / "test_my_extension.py").unlink()
    (root / "tests" / "__init__.py").unlink()
    (root / "tests").rmdir()

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert [item.file for item in result.errors] == ["tests/"]


def test_unreadable_yaml_is_reported_with_file_name(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "extension.yaml").write_text("name: [unclosed\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert result.errors[0].file == "extension.yaml"
    assert "not valid YAML or JSON" in result.errors[0].message


def test_duplicate_manifest_key_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "extension.yaml").write_text(
        "name: my-extension\nname: other\nversion: 1.0.0\nentry_point: src/main.py\n",
        encoding="utf-8",
    )

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    error = result.errors[0]
    assert error.file == "extension.yaml"
    assert error.field == "name"
    assert "line 2" in error.message
    assert "Delete one" in error.fix


def test_duplicate_config_key_is_an_error_with_fix(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "config.yaml").write_text("timeout: 1\ntimeout: 2\n", encoding="utf-8")

    result = ExtensionValidator().validate(root)

    assert not result.is_valid
    assert any(e.file == "config.yaml" and e.field == "timeout" for e in result.errors)


def test_messages_helper_lists_all_seeded_errors(tmp_path: Path) -> None:
    root = _scaffold(tmp_path)
    (root / "extension.yaml").write_text("name: my-extension\n", encoding="utf-8")

    messages = _messages(root)

    assert any(severity == "error" and field == "entry_point" for severity, field, _ in messages)
