"""Tests for the extension CLI error type."""

from __future__ import annotations

from brave_core_sdk.extension_cli.extension_cli_error import ExtensionCliError


def test_error_keeps_message_and_fix() -> None:
    error = ExtensionCliError(message="bad input", fix="change it")

    assert str(error) == "bad input"
    assert error.fix == "change it"
