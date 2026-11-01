"""Errors raised while operating the Core Bus."""

from brave.core.exceptions.base import BraveError


class BusError(BraveError):
    """Raised when a bus operation cannot be completed."""
