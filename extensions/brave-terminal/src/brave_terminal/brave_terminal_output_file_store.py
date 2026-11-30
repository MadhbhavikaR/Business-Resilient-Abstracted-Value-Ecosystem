"""Temporary full-output files for truncated command output. Expired files are deleted."""

from __future__ import annotations

import logging
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

_LOGGER = logging.getLogger("brave.terminal")
_FILE_PREFIX = "brave-terminal-"
_FILE_SUFFIX = ".log"


class OutputFileStore:
    """Writes full command output to temp files and deletes them after a TTL.

    Args:
        ttl_seconds: Seconds a saved file stays on disk.
        clock: Monotonic clock in seconds. Injected by tests.
    """

    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._expires_at: dict[Path, float] = {}

    def save(self, command: str, output: str) -> Path:
        """Write the command and its output to a new file and return its path.

        Raises:
            OSError: When the file cannot be written. No partial file is kept.
        """
        fd, name = tempfile.mkstemp(prefix=_FILE_PREFIX, suffix=_FILE_SUFFIX, text=True)
        path = Path(name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(f"> {command}\n{output}\n")
        except OSError:
            path.unlink(missing_ok=True)
            raise
        self._expires_at[path] = self._clock() + self._ttl
        return path

    def purge_expired(self) -> None:
        """Delete every saved file whose TTL has passed."""
        now = self._clock()
        for path, expires_at in list(self._expires_at.items()):
            if expires_at > now:
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                _LOGGER.warning("could not delete expired terminal output file %s", path, exc_info=True)
                continue
            del self._expires_at[path]
