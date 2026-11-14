"""Screen-local model for header state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeaderScreenModel:
    """Minimal header state contract."""

    unread_count: int
