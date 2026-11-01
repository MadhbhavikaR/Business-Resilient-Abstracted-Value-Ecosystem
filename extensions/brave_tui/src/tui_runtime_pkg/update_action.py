"""Update action model for release notifications."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UpdateAction:
    """Actionable update signal for one target."""

    text: str
    action_command: str
