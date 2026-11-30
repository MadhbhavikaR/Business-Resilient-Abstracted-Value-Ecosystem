"""Tests for the terminal extension headless CLI command."""

from __future__ import annotations

import pytest

from brave_core_sdk import CliCommand

from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_cli_commands import TerminalCliCommands


@pytest.fixture
def run_command() -> CliCommand:
    runner = CommandRunner(None)
    return TerminalCliCommands(runner, default_timeout_seconds=5.0).commands()[0]


def test_command_is_named_and_described(run_command: CliCommand) -> None:
    assert run_command.name == "terminal:run"
    assert run_command.summary.strip()


def test_success_returns_output_and_zero_exit(run_command: CliCommand) -> None:
    result = run_command.invoke({"command": "echo hello"})

    assert result.exit_code == 0
    assert result.text == "hello"
    assert result.data == {"exit_code": 0, "timed_out": False, "output": "hello"}


def test_nonzero_exit_is_passed_through(run_command: CliCommand) -> None:
    result = run_command.invoke({"command": "exit 3"})

    assert result.exit_code == 3
    assert result.data["exit_code"] == 3


def test_timeout_returns_124(run_command: CliCommand) -> None:
    result = run_command.invoke({"command": "sleep 5", "timeout": "0.2"})

    assert result.exit_code == 124
    assert result.data["timed_out"] is True
    assert result.data["exit_code"] is None


def test_missing_command_is_a_usage_error(run_command: CliCommand) -> None:
    with pytest.raises(ValueError, match="missing required input"):
        run_command.invoke({})
