"""Tests for the shared ``<harness>:check`` command builder."""

from __future__ import annotations

import pytest

from brave_agents_sdk.harness_check_command import HarnessCheckCommand
from doubles.brave_agents_sdk.found_resolver import FoundResolver
from doubles.brave_agents_sdk.missing_resolver import MissingResolver


def test_command_name_uses_harness_group() -> None:
    command = HarnessCheckCommand("pi", "pi", FoundResolver()).command()

    assert command.name == "pi:check"


def test_found_executable_returns_zero_and_path() -> None:
    command = HarnessCheckCommand("copilot", "copilot", FoundResolver()).command()

    result = command.handler({})

    assert result.exit_code == 0
    assert result.data == {
        "harness": "copilot",
        "executable": "copilot",
        "path": "/usr/local/bin/copilot",
    }
    assert result.text == "copilot: /usr/local/bin/copilot"


def test_missing_executable_returns_one_with_fix_line() -> None:
    command = HarnessCheckCommand("pi", "pi", MissingResolver()).command()

    result = command.handler({})

    assert result.exit_code == 1
    assert result.data["path"] is None
    assert "harness executable not found: pi" in result.text
    assert "fix: install pi and add it to PATH" in result.text


@pytest.mark.parametrize("harness", ["copilot", "pi"])
def test_summary_names_the_harness(harness: str) -> None:
    command = HarnessCheckCommand(harness, harness, FoundResolver()).command()

    assert harness in command.summary
