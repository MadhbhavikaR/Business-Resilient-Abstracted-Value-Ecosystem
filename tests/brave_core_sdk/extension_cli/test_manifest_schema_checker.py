"""Tests for JSON Schema checks of the extension manifest."""

from __future__ import annotations

from brave_core_sdk.extension_cli.diagnostic import ERROR
from brave_core_sdk.extension_cli.manifest_schema_checker import ManifestSchemaChecker


def _valid() -> dict[str, object]:
    return {
        "name": "my-extension",
        "version": "1.0.0",
        "entry_point": "my_extension.extension:MyExtension",
    }


def test_valid_minimal_manifest_has_no_diagnostics() -> None:
    assert ManifestSchemaChecker().check(_valid(), "extension.yaml") == []


def test_missing_required_field_names_the_field_and_fix() -> None:
    document = _valid()
    del document["entry_point"]

    diagnostics = ManifestSchemaChecker().check(document, "extension.yaml")

    assert len(diagnostics) == 1
    assert diagnostics[0].severity == ERROR
    assert diagnostics[0].field == "entry_point"
    assert "required" in diagnostics[0].message
    assert diagnostics[0].fix


def test_unknown_field_is_reported_with_allowed_list() -> None:
    document = _valid()
    document["entrypoint"] = "src/main.py"

    diagnostics = ManifestSchemaChecker().check(document, "extension.yaml")

    assert [item.field for item in diagnostics] == ["entrypoint"]
    assert "Allowed fields" in diagnostics[0].fix


def test_bad_version_pattern_is_reported() -> None:
    document = _valid()
    document["version"] = "one"

    diagnostics = ManifestSchemaChecker().check(document, "extension.yaml")

    assert [item.field for item in diagnostics] == ["version"]
    assert "does not match" in diagnostics[0].message


def test_non_mapping_document_is_reported() -> None:
    diagnostics = ManifestSchemaChecker().check(["not", "a", "mapping"], "extension.yaml")

    assert len(diagnostics) == 1
    assert diagnostics[0].severity == ERROR
