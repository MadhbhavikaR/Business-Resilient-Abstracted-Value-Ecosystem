"""Model for the authorization header auth popup workspace screen."""

from __future__ import annotations

from collections.abc import Mapping


class AuthAuthorizationHeaderPopupModel:
    """Validate the full Authorization header value."""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return the authorization header payload.

        Raises:
            ValueError: The header value is missing.
        """
        header = str(values.get("authorization_header", "")).strip()
        if not header:
            raise ValueError(
                "authorization header value is required. fix: enter the full Authorization header value"
            )
        return {"authorization_header": header}
