"""Thread-safe cancellation flag for one harness invocation."""

from __future__ import annotations

import threading

from typing import Self


class CancelToken:
    """Signals that the caller wants the invocation to stop."""

    def __init__(self, parent: Self | None = None) -> None:
        self._event = threading.Event()
        self._parent = parent

    def cancel(self) -> None:
        """Request cancellation. Safe to call from any thread."""
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        """Return True once cancellation was requested."""
        return self._event.is_set() or (self._parent is not None and self._parent.is_cancelled)
