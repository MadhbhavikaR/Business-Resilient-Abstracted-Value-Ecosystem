"""Model for the environment auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping


class AuthEnvironmentPopupModel:
    """Hold the environment confirmation. The popup has no input."""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return an empty payload. The popup has no input."""
        return {}
