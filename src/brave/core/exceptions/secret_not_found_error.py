"""Error raised when a requested secret is absent from the store."""

from brave.core.exceptions.base import BraveError


class SecretNotFoundError(BraveError):
    """Raised when a named secret has not been stored yet."""
