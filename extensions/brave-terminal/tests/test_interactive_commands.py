"""Matching of commands that run in a live terminal."""

from __future__ import annotations

import pytest
from brave_terminal.brave_terminal_interactive_commands import is_allowed, program_name


@pytest.mark.parametrize(
    "command",
    ["pi", "pi --help", "/opt/homebrew/bin/pi", "PI", "pi.exe chat", "  pi  "],
)
def test_matches_listed_program(command: str) -> None:
    assert is_allowed(command, ("pi",)) is True


@pytest.mark.parametrize("command", ["", "echo pi", "pip install x", "pi-tools", "date"])
def test_rejects_other_programs(command: str) -> None:
    assert is_allowed(command, ("pi",)) is False


def test_unbalanced_quote_has_no_program_name() -> None:
    assert program_name('pi "unterminated') is None
    assert is_allowed('pi "unterminated', ("pi",)) is False


def test_empty_list_allows_nothing() -> None:
    assert is_allowed("pi", ()) is False
