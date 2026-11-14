"""Kinds of question that ``interaction.request`` can ask."""

from __future__ import annotations

from enum import Enum


class InteractionKind(str, Enum):
    """Supported interaction kinds. The value is the payload ``kind`` string."""

    TEXT = "text"
    CONFIRM = "confirm"
    SINGLE_CHOICE = "single_choice"
    MULTI_CHOICE = "multi_choice"
    SECRET = "secret"
    FILE = "file"
    APPROVE_DENY = "approve_deny"

    @property
    def needs_choices(self) -> bool:
        """Return True when the kind requires a list of choices."""
        return self in (InteractionKind.SINGLE_CHOICE, InteractionKind.MULTI_CHOICE)
