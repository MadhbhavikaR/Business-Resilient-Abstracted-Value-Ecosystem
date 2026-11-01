"""Raised when an extension manifest is missing required data or malformed."""

from brave.core.exceptions.extension_error import ExtensionError


class InvalidManifestError(ExtensionError):
    """Raised when an extension manifest cannot be parsed or fails validation."""
