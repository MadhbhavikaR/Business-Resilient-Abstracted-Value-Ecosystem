"""Typed settings for the terminal extension, read from config.yaml defaults."""

from __future__ import annotations

import shlex
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class TerminalSettings:
    """Validated runtime settings for ``!`` and ``!!`` input handling."""

    ttl_seconds: float = 10.0
    block_timeout_seconds: float = 60.0
    show_bang_in_terminal: bool = True
    shell: tuple[str, ...] | None = None
    output_preview_lines: int = 10
    output_file_ttl_seconds: float = 600.0
    interactive_commands: tuple[str, ...] = ("pi",)
    persist_shell_state: bool = True
    colour_output: bool = True

    @classmethod
    def from_config(cls, values: Mapping[str, object]) -> TerminalSettings:
        ttl = _positive_number(values, "ttl_seconds", 10.0)
        timeout = _positive_number(values, "block_timeout_seconds", 60.0)
        show = _boolean(values, "show_bang_in_terminal", True)
        return cls(
            ttl_seconds=ttl,
            block_timeout_seconds=timeout,
            show_bang_in_terminal=show,
            # Command execution uses an argv prefix rather than shell=True.
            shell=_shell_argv_prefix(values.get("shell", "")),  # nosec B604: argv-based command execution
            output_preview_lines=_positive_int(values, "output_preview_lines", 10),
            output_file_ttl_seconds=_positive_number(values, "output_file_ttl_seconds", 600.0),
            interactive_commands=_program_names(values.get("interactive_commands", ["pi"])),
            persist_shell_state=_boolean(values, "persist_shell_state", True),
            colour_output=_boolean(values, "colour_output", True),
        )


def _boolean(values: Mapping[str, object], key: str, default: bool) -> bool:
    raw = values.get(key, default)
    if not isinstance(raw, bool):
        raise ValueError(f"{key} must be a boolean.")
    return raw


def _program_names(raw: object) -> tuple[str, ...]:
    """Parse ``interactive_commands``: a list of program names run in a live terminal."""
    if not isinstance(raw, (list, tuple)):
        raise ValueError("interactive_commands must be a list of program names.")
    names: list[str] = []
    for item in raw:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("interactive_commands entries must be non-empty strings.")
        names.append(item.strip())
    return tuple(names)


def _shell_argv_prefix(raw: object) -> tuple[str, ...] | None:
    """Parse the ``shell`` setting into an argv prefix. Empty means the platform default shell.

    The value is split into argv and run without a shell interpreter of its own, so
    the operator configures the program, and the user's typed command is its final argument.
    """
    if not isinstance(raw, str):
        raise ValueError("shell must be a string.")
    parts = tuple(shlex.split(raw))
    return parts or None


def _positive_number(values: Mapping[str, object], key: str, default: float) -> float:
    raw = values.get(key, default)
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{key} must be a number.")
    if raw <= 0:
        raise ValueError(f"{key} must be greater than zero.")
    return float(raw)


def _positive_int(values: Mapping[str, object], key: str, default: int) -> int:
    raw = values.get(key, default)
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"{key} must be an integer.")
    if raw <= 0:
        raise ValueError(f"{key} must be greater than zero.")
    return raw
