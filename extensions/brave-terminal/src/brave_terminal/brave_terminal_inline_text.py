"""Text formatting helpers for terminal output shown in the command center."""

from __future__ import annotations

import re

_ANSI_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")


def strip_ansi(output: str) -> str:
    """Remove ANSI escape sequences, such as colour codes, from ``output``."""
    return _ANSI_PATTERN.sub("", output)


def inline_text(output: str) -> str:
    """Remove colour codes, then collapse all whitespace, including newlines, into single spaces."""
    return " ".join(strip_ansi(output).split())
