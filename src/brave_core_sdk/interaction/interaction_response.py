"""The answer returned by an interaction renderer."""

from __future__ import annotations

from dataclasses import dataclass

InteractionValue = str | bool | list[str] | None


@dataclass(frozen=True)
class InteractionResponse:
    """The user answer for one request.

    Attributes:
        value: The answer. ``None`` when the user cancelled.
        cancelled: True when the user closed the prompt without answering.

    """

    value: InteractionValue
    cancelled: bool = False

    def to_payload(self) -> dict[str, object]:
        """Return the JSON object that the capability returns."""
        return {"value": self.value, "cancelled": self.cancelled}
