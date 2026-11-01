"""Raised when an unknown extension name is referenced."""

from brave.core.exceptions.extension_error import ExtensionError


class ExtensionNotFoundError(ExtensionError):
    """Raised when an extension does not exist in the registry or lifecycle."""
