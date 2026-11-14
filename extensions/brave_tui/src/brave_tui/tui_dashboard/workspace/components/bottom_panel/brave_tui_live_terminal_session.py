"""Protocol for a live terminal session that the output panel can draw and type into."""

from __future__ import annotations

from typing import Protocol

from rich.text import Text


class LiveTerminalSession(Protocol):
    """A running program with a screen. The TUI draws ``snapshot`` and sends keys with ``write``."""

    @property
    def is_running(self) -> bool: ...

    @property
    def version(self) -> int: ...

    def snapshot(self) -> Text: ...

    def write(self, data: bytes) -> None: ...

    def resize(self, rows: int, cols: int) -> None: ...

    def stop(self) -> None: ...
