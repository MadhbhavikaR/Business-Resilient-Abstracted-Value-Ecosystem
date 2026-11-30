"""Model for the bearer-token capture consent popup."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class AuthCapturePopupModel:
    """Values that fill the consent screen and the headless notice."""

    provider: str = ""
    origin: str = ""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return the consent payload for the CLI and the screen.

        Raises:
            ValueError: The provider name or the origin is missing or not an HTTP(S) URL.
        """
        provider = str(values.get("provider", "")).strip()
        origin = str(values.get("origin", "")).strip().rstrip("/")
        if not provider:
            raise ValueError("provider is required. fix: pass the auth provider name, for example capture")
        if not origin.startswith(("https://", "http://")):
            raise ValueError(
                f"origin '{origin}' must start with https://. fix: pass the site origin, for example https://host"
            )
        return {"provider": provider, "origin": origin}

    def notice(self) -> str:
        """Return the consent text. It states what the capture reads and where the token goes."""
        return (
            "The auth extension will open Microsoft Edge and capture the bearer token of your own "
            f"signed-in session at {self.origin} for provider '{self.provider}'. "
            "Only that token is kept, in the encrypted auth store. Nothing is printed or logged."
        )

    def to_placeholders(self) -> dict[str, object]:
        """Return the ``${key}`` values for the BSML template."""
        return {
            "provider": self.provider,
            "origin": self.origin,
            "notice": self.notice(),
        }
