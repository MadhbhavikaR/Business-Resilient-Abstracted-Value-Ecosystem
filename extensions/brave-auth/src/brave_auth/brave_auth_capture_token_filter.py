"""Accept or reject one request header as the captured bearer token."""

from __future__ import annotations

import base64
import json
import re
from urllib.parse import urlsplit

from brave_auth.brave_auth_capture_settings import AuthCaptureSettings
from brave_auth.brave_auth_record import TokenRecord

MIN_REMAINING_SECONDS = 30.0
_BEARER = re.compile(r"^Bearer\s+(\S+)$", re.IGNORECASE)


class AuthCaptureTokenFilter:
    """Keep only Bearer tokens sent to the configured origin and path prefix.

    A token that expires within ``MIN_REMAINING_SECONDS`` is rejected.
    A token without a readable JWT ``exp`` claim is kept with ``expires_at`` 0,
    so the auth client captures it again on the next use.
    """

    def __init__(self, settings: AuthCaptureSettings) -> None:
        self._settings = settings

    def accept(self, url: str, authorization: str, now: float) -> TokenRecord | None:
        """Return a token record for a matching request, or ``None`` for any other request."""
        if not self._matches_target(url):
            return None
        match = _BEARER.match(str(authorization or "").strip())
        if match is None:
            return None
        token = match.group(1)
        expires_at = _jwt_expiry(token)
        if expires_at is not None and expires_at - now < MIN_REMAINING_SECONDS:
            return None
        return TokenRecord(
            access_token=token,
            expires_at=expires_at or 0.0,
            obtained_at=now,
        )

    def _matches_target(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = urlsplit(self._settings.origin)
        if (parts.scheme, parts.netloc) != (origin.scheme, origin.netloc):
            return False
        return parts.path.startswith(self._settings.path_prefix)


def _jwt_expiry(token: str) -> float | None:
    pieces = token.split(".")
    if len(pieces) != 3:
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(pieces[1] + "=" * (-len(pieces[1]) % 4)))
    except ValueError:
        return None
    exp = payload.get("exp") if isinstance(payload, dict) else None
    if isinstance(exp, bool) or not isinstance(exp, (int, float)):
        return None
    return float(exp)
