"""Keeps the last lines written to a process stderr for error messages."""

from __future__ import annotations

import collections
import threading
from typing import BinaryIO


class StderrTail:
    """Drains stderr on a daemon thread and keeps the last few lines.

    Draining stops the process from blocking when its stderr pipe is full.

    Args:
        stream: Binary stderr of a harness process.
        max_lines: Number of trailing lines to keep.
    """

    def __init__(self, stream: BinaryIO, max_lines: int = 20) -> None:
        self._stream = stream
        self._lines: collections.deque[str] = collections.deque(maxlen=max_lines)
        self._thread = threading.Thread(target=self._run, name="harness-stderr", daemon=True)

    def start(self) -> None:
        """Start draining in the background."""
        self._thread.start()

    def text(self) -> str:
        """Return the kept lines joined with newlines."""
        return "\n".join(self._lines)

    def _run(self) -> None:
        for raw_line in iter(self._stream.readline, b""):
            self._lines.append(raw_line.decode("utf-8", errors="replace").rstrip())
