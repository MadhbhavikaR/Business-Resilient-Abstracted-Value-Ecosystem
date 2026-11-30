"""Clock port used to stamp run events."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Clock(ABC):
    """Source of UTC timestamps in ISO 8601 form."""

    @abstractmethod
    def now_iso(self) -> str:
        """Return the current time as an ISO 8601 string."""
