"""Tests for config.yaml schema checks."""

from __future__ import annotations

from brave_core_sdk.extension_cli.config_file_checker import ConfigFileChecker


def test_flat_dotted_keys_are_valid() -> None:
    document = {"greeting": "Hello", "db.host": "localhost"}
    diagnostics = ConfigFileChecker().check(document, "config.yaml")

    assert diagnostics == []


def test_empty_file_is_valid() -> None:
    assert ConfigFileChecker().check(None, "config.yaml") == []


def test_key_with_space_reports_field_and_fix() -> None:
    diagnostics = ConfigFileChecker().check({"bad key": 1}, "config.yaml")

    assert len(diagnostics) == 1
    error = diagnostics[0]
    assert error.severity == "error"
    assert error.file == "config.yaml"
    assert error.field == "bad key"
    assert "dotted name" in error.message
    assert "Remove spaces" in error.fix


def test_top_level_list_reports_key_value_fix() -> None:
    diagnostics = ConfigFileChecker().check(["a", "b"], "config.yaml")

    assert len(diagnostics) == 1
    assert diagnostics[0].field == "-"
    assert "not of type 'object'" in diagnostics[0].message
    assert "key: value" in diagnostics[0].fix
