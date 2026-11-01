"""Raised when a bus output cannot be serialized or deserialized."""

from brave.core.exceptions.base import BraveError


class SerializationError(BraveError):
    """Raised for invalid payloads or malformed output documents."""
