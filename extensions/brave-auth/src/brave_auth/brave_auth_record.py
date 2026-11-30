"""Persistent representation of one Auth token grant."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenRecord:
    """One issued or refreshed token set, stored encrypted at rest.

    ``expires_at`` is an absolute epoch-seconds deadline; 0 means the issuer
    reported no lifetime and the record counts as expired (re-fetched).
    """

    access_token: str
    expires_at: float = 0.0
    refresh_token: str | None = None
    scope: str = ""
    obtained_at: float = 0.0

    def as_json(self) -> dict[str, object]:
        """Plain-mapping form for JSON serialization into the secret store."""
        return dataclasses.asdict(self)

    @classmethod
    def from_json(cls, data: object) -> "TokenRecord":
        """Rebuild a record from its stored mapping; raise ValueError when malformed."""
        if not isinstance(data, dict):
            raise ValueError("token record must be a JSON object")
        access_token = data.get("access_token")
        if not (isinstance(access_token, str) and access_token):
            raise ValueError("token record needs a non-empty 'access_token' string")
        refresh_token = data.get("refresh_token")
        if not (refresh_token is None or (isinstance(refresh_token, str) and refresh_token)):
            raise ValueError("'refresh_token' must be a non-empty string or null")
        try:
            expires_at = float(data.get("expires_at", 0.0))
            obtained_at = float(data.get("obtained_at", 0.0))
            scope = str(data.get("scope", ""))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"token record fields are malformed: {exc}") from exc
        return cls(
            access_token=access_token,
            expires_at=expires_at,
            refresh_token=None if refresh_token is None else str(refresh_token),
            scope=scope,
            obtained_at=obtained_at,
        )
