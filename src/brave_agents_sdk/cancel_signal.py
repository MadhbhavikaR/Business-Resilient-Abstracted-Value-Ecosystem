"""Read-only cancellation check that harness adapters poll."""

from __future__ import annotations

from typing import Protocol


class CancelSignal(Protocol):
    """Reports whether the caller asked to stop an invocation.

    Attributes:
        is_cancelled: True when the caller requested cancellation.
    """

    @property
    def is_cancelled(self) -> bool:
        """Return True when the caller requested cancellation."""
