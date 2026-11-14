"""Matching of commands that run in a live terminal."""

from __future__ import annotations

import pytest
from terminal.terminal_interactive_commands import is_interactive


@pytest.mark.parametrize(
    "command",
    ["pi", "pi --help", "/opt/homebrew/bin/pi", "PI", "pi.exe chat", "  pi  "],
)
def test_matches_configured_program(command: str) -> None:
    assert is_interactive(command, ("pi",)) is True


@pytest.mark.parametrize("command", ["", "echo pi", "pip install x", "pi-tools", "date"])
def test_rejects_other_programs(command: str) -> None:
    assert is_interactive(command, ("pi",)) is False


def test_unbalanced_quote_is_not_interactive() -> None:
    assert is_interactive('pi "unterminated', ("pi",)) is False


def test_empty_configured_list_matches_nothing() -> None:
    assert is_interactive("pi", ()) is False
