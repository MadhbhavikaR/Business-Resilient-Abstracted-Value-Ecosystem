"""Error type for developer-facing failures with a fix suggestion."""

from __future__ import annotations


class ExtensionCliError(Exception):
    """Failure that the extension CLI reports with a fix suggestion.

    Attributes:
        fix: What the developer must do next.

    """

    def __init__(self, message: str, fix: str) -> None:
        """Store the failure message and its fix suggestion."""
        super().__init__(message)
        self.fix: str = fix
