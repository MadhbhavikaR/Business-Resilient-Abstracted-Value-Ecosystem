"""Error raised when an encrypted secrets file cannot be read."""

from brave.core.exceptions.base import BraveError


class InvalidSecretStoreError(BraveError):
    """Raised for corrupt, truncated or undecryptable secrets files."""
