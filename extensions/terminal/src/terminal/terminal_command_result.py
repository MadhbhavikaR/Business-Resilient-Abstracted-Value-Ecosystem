"""Captured result of one shell command run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandResult:
    """Exit code, combined output, and timeout flag for one command."""

    exit_code: int | None
    output: str
    timed_out: bool
