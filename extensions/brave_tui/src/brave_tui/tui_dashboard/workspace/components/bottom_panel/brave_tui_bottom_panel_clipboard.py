"""Copies bottom panel text to the operating system clipboard."""

from __future__ import annotations

import logging
import shutil
import subprocess
import sys

_LOGGER = logging.getLogger("brave.tui")
CLIPBOARD_TIMEOUT_SECONDS = 5


def write_system_clipboard(text: str) -> bool:
    """Write text with the native clipboard tool. Return False when no tool exists or it fails."""
    command = _native_command()
    if command is None:
        return False
    args, encoding = command
    try:
        # The tools keep running to own the clipboard, so their output streams must not stay open.
        subprocess.run(
            args,
            input=text.encode(encoding),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=CLIPBOARD_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        _LOGGER.warning("could not write the system clipboard with %s", args[0], exc_info=True)
        return False
    return True


def _native_command() -> tuple[list[str], str] | None:
    """Return the clipboard command and the encoding it reads. Return None when Linux has no tool."""
    if sys.platform == "darwin":
        return ["pbcopy"], "utf-8"
    if sys.platform == "win32":
        return ["clip"], "utf-16-le"
    if shutil.which("wl-copy"):
        return ["wl-copy"], "utf-8"
    if shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard"], "utf-8"
    return None
