"""Typed footer icon contribution model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FooterIconContribution:
    """One extension-owned footer icon contribution."""

    extension_id: str
    icon_id: str
    icon: str
    value: str
    tooltip: str
    active: bool = True
    priority: int = 0
    context: str = "global"
