"""Tests for the diagnostic value object and the validation result collector."""

from __future__ import annotations

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


def _diag() -> Diagnostic:
    return Diagnostic(severity=ERROR, file="extension.yaml", field="sdk", message="bad", fix="fix it")


def test_format_shows_location_message_and_fix() -> None:
    text = _diag().format()

    assert text == "error: extension.yaml: sdk: bad\n  fix: fix it"
