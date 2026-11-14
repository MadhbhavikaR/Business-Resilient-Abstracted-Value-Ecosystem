"""Tests for the validation result collector."""

from __future__ import annotations

from brave_core_sdk.extension_cli.diagnostic import ERROR, WARNING, Diagnostic
from brave_core_sdk.extension_cli.validation_result import ValidationResult


def _diag(severity: str) -> Diagnostic:
    return Diagnostic(severity=severity, file="extension.yaml", field="sdk", message="bad", fix="fix it")


def test_result_separates_errors_and_warnings() -> None:
    result = ValidationResult()
    result.add(_diag(ERROR))
    result.add(_diag(WARNING))

    assert len(result.errors) == 1
    assert len(result.warnings) == 1
    assert not result.is_valid


def test_result_with_only_warnings_is_valid() -> None:
    result = ValidationResult()
    result.add(_diag(WARNING))

    assert result.is_valid
