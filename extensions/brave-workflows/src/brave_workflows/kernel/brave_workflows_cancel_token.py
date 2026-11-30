"""Thread-safe cancellation flag for one harness invocation."""

from __future__ import annotations

import threading


class CancelToken:
    """Signals that the caller wants the invocation to stop."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        """Request cancellation. Safe to call from any thread."""
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        """Return True once cancellation was requested."""
        return self._event.is_set()
