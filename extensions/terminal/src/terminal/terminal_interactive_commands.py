"""Decides whether a ``!!`` command runs in a live pseudo-terminal instead of being captured."""

from __future__ import annotations

import os
import shlex
from collections.abc import Iterable
from pathlib import PurePath


def is_interactive(command: str, names: Iterable[str]) -> bool:
    """Return True when the first word of ``command`` names an interactive program.

    Live terminals need POSIX pseudo-terminals, so this always returns False on Windows.
    """
    if os.name == "nt":
        return False
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    if not words:
        return False
    program = PurePath(words[0]).name.lower()
    if program.endswith(".exe"):
        program = program[: -len(".exe")]
    wanted = {name.lower() for name in names}
    return program in wanted
