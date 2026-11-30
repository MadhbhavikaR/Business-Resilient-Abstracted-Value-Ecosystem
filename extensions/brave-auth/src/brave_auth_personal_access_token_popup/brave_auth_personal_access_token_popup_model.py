"""Model for the personal access token auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping


class AuthPersonalAccessTokenPopupModel:
    """Validate the personal access token."""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return the token payload.

        Raises:
            ValueError: The token is missing.
        """
        token = str(values.get("token", "")).strip()
        if not token:
            raise ValueError("personal access token is required. fix: enter a personal access token")
        return {"token": token}
