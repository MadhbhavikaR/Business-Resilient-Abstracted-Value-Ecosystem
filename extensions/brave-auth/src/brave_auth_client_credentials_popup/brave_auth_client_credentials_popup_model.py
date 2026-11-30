"""Model for the client credentials auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping


class AuthClientCredentialsPopupModel:
    """Hold the client credentials confirmation. The popup has no input."""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return an empty payload. The popup has no input."""
        return {}
