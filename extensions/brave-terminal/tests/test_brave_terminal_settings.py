"""Settings validation for the terminal extension."""

from __future__ import annotations

import pytest
from brave_terminal.brave_terminal_settings import TerminalSettings


def test_interactive_commands_default_to_pi_only() -> None:
    assert TerminalSettings.from_config({}).interactive_commands == ("pi",)


def test_reads_configured_interactive_commands() -> None:
    settings = TerminalSettings.from_config({"interactive_commands": ["pi", " vim "]})

    assert settings.interactive_commands == ("pi", "vim")


@pytest.mark.parametrize("raw", ["pi", [""], [3]])
def test_rejects_invalid_interactive_commands(raw: object) -> None:
    with pytest.raises(ValueError, match="interactive_commands"):
        TerminalSettings.from_config({"interactive_commands": raw})


def test_defaults_match_config_yaml() -> None:
    settings = TerminalSettings.from_config({})

    assert settings.ttl_seconds == 10.0
    assert settings.block_timeout_seconds == 60.0
    assert settings.show_bang_in_terminal is True


def test_reads_configured_values() -> None:
    settings = TerminalSettings.from_config(
        {"ttl_seconds": 3, "block_timeout_seconds": 5.5, "show_bang_in_terminal": False}
    )

    assert settings.ttl_seconds == 3.0
    assert settings.block_timeout_seconds == 5.5
    assert settings.show_bang_in_terminal is False


@pytest.mark.parametrize("key", ["ttl_seconds", "block_timeout_seconds"])
def test_rejects_non_positive_numbers(key: str) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        TerminalSettings.from_config({key: 0})


@pytest.mark.parametrize("value", ["10", True, None])
def test_rejects_non_numeric_ttl(value: object) -> None:
    with pytest.raises(ValueError, match="must be a number"):
        TerminalSettings.from_config({"ttl_seconds": value})


def test_rejects_non_boolean_show_flag() -> None:
    with pytest.raises(ValueError, match="must be a boolean"):
        TerminalSettings.from_config({"show_bang_in_terminal": "yes"})


def test_shell_defaults_to_platform_default() -> None:
    assert TerminalSettings.from_config({}).shell is None
    assert TerminalSettings.from_config({"shell": "  "}).shell is None


def test_shell_parses_command_and_arguments() -> None:
    settings = TerminalSettings.from_config({"shell": "bash -l"})

    assert settings.shell == ("bash", "-l")


def test_rejects_non_string_shell() -> None:
    with pytest.raises(ValueError, match="shell must be a string"):
        TerminalSettings.from_config({"shell": ["bash"]})
