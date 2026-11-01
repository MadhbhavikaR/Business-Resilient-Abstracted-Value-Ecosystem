"""Raised when an extension entry point cannot be loaded into a contract instance."""

from brave.core.exceptions.extension_error import ExtensionError


class ExtensionLoadError(ExtensionError):
    """Raised when an extension entry point is missing, unimportable, or invalid."""
