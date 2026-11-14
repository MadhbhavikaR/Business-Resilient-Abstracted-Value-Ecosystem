"""Error raised when no shared file matches an owner and name."""

from brave.core.exceptions.base import BraveError


class SharedFileNotFoundError(BraveError):
    """Raised when a shared file has no stored version for the owner."""
