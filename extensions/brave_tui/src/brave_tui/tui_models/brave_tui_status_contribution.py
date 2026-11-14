"""Typed footer status contribution model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StatusContribution:
    """One extension-owned footer status contribution."""

    extension_id: str
    slot: str
    text: str
    priority: int = 0
    context: str = "global"
