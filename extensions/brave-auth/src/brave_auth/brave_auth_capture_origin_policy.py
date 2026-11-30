"""Decide which site origins a bearer-token capture provider may use."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class AuthCaptureOriginPolicy:
    """Allow bearer-token capture only for origins in ``allowed_origins``.

    An empty list rejects every origin.
    """

    allowed_origins: frozenset[str]

    @classmethod
    def from_section(cls, section: dict[str, object]) -> AuthCaptureOriginPolicy:
        """Read the ``origin_policy`` block of the auth config.

        Raises:
            ValueError: The block has the wrong shape or an allowed origin is not a URL.
        """
        raw = section.get("origin_policy") or {}
        if not isinstance(raw, dict):
            raise ValueError(
                "auth 'origin_policy' must be a mapping. "
                "fix: set extensions.brave-auth.origin_policy.allowed_origins to a list of origins"
            )
        allowed = raw.get("allowed_origins") or []
        if not isinstance(allowed, list):
            raise ValueError(
                "auth 'origin_policy.allowed_origins' must be a list of origins. "
                "fix: set extensions.brave-auth.origin_policy.allowed_origins, for example [https://app.example.test]"
            )
        return cls(allowed_origins=frozenset(_normalise(str(item)) for item in allowed))

    def check(self, provider: str, origin: str) -> None:
        """Raise when the provider origin is not in the allowlist.

        Raises:
            ValueError: The origin is not allowed. The message names the fix.
        """
        if _normalise(origin) in self.allowed_origins:
            return
        raise ValueError(
            f"auth provider '{provider}' origin '{origin}' is not in "
            "extensions.brave-auth.origin_policy.allowed_origins. "
            f"fix: add '{origin}' to extensions.brave-auth.origin_policy.allowed_origins"
        )


def _normalise(value: str) -> str:
    parts = urlsplit(value.strip().rstrip("/"))
    if parts.scheme not in ("https", "http") or not parts.hostname:
        raise ValueError(
            f"origin '{value}' is not a valid URL. fix: use a scheme and host, for example https://app.example.test"
        )
    return f"{parts.scheme}://{parts.netloc}".lower()
