"""Errors raised by the extension lifecycle services."""

from brave.core.exceptions.base import BraveError


class ExtensionError(BraveError):
    """Raised when an extension operation cannot be completed."""
