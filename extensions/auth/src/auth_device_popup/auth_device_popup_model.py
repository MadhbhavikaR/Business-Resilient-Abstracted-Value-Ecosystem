"""Model for the device-code auth popup workspace screen."""

from __future__ import annotations

from dataclasses import dataclass, replace
from collections.abc import Mapping

NO_MESSAGE_TEXT = "No device-code message available."
NO_CODE_TEXT = "(code unavailable)"
NO_URL_TEXT = "(URL unavailable)"
COPIED_CODE_TEXT = "copied device code"
COPIED_URL_TEXT = "copied verification URL"
COPIED_MESSAGE_TEXT = "copied popup instructions"
COPY_EMPTY_TEXT = "nothing available to copy"
CANCELLED_TEXT = "auth flow cancellation requested"


@dataclass(frozen=True)
class AuthDevicePopupModel:
    """Values that fill the placeholders of the device-code BSML screen."""

    user_code: str = ""
    verification_url: str = ""
    message: str = ""
    feedback: str = ""

    @staticmethod
    def validate(values: Mapping[str, str]) -> dict[str, str]:
        """Return the device payload for the CLI and the screen.

        Raises:
            ValueError: The code or the verification URL is missing.
        """
        user_code = str(values.get("user_code", "")).strip()
        verification_url = str(values.get("verification_url", "")).strip()
        if not user_code or not verification_url:
            raise ValueError(
                "device code and verification URL are required. "
                "fix: enter the device code and the verification URL"
            )
        payload = {"user_code": user_code, "verification_url": verification_url}
        message = str(values.get("message", "")).strip()
        if message:
            payload["message"] = message
        return payload

    def with_feedback(self, feedback: str) -> AuthDevicePopupModel:
        """Return a copy that shows ``feedback`` on the next render."""
        return replace(self, feedback=feedback)

    def to_placeholders(self) -> dict[str, object]:
        """Return the ``${key}`` values for the BSML template."""
        return {
            "user_code": self.user_code.strip() or NO_CODE_TEXT,
            "verification_url": self.verification_url.strip() or NO_URL_TEXT,
            "message": self.message.strip() or NO_MESSAGE_TEXT,
            "feedback": self.feedback,
        }
