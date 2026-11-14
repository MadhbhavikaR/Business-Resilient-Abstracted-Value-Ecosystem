"""Model for the basic auth credential popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping


class AuthBasicPopupModel:
    """Validate the username and password for HTTP basic auth."""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return the basic payload.

        Raises:
            ValueError: The username or the password is missing.
        """
        username = str(values.get("username", "")).strip()
        password = str(values.get("password", "")).strip()
        if not username or not password:
            raise ValueError(
                "basic auth requires username and password. fix: enter a username and a password"
            )
        return {"username": username, "password": password}
