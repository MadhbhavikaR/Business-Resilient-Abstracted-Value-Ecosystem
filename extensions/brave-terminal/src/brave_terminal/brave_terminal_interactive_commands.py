"""Decides whether a ``!!`` command may run, based on the allowed program names."""

from __future__ import annotations

import os
import shlex
from collections.abc import Iterable
from pathlib import PurePath


def live_terminals_supported() -> bool:
    """Return True when this platform can run live terminals (POSIX pseudo-terminals)."""
    return os.name != "nt"


def program_name(command: str) -> str | None:
    """Return the lower-case program name that starts ``command``, or None when unreadable."""
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    if not words:
        return None
    program = PurePath(words[0]).name.lower()
    if program.endswith(".exe"):
        program = program[: -len(".exe")]
    return program


def is_allowed(command: str, names: Iterable[str]) -> bool:
    """Return True when the program of ``command`` is listed in ``names``."""
    program = program_name(command)
    return program is not None and program in {name.lower() for name in names}
