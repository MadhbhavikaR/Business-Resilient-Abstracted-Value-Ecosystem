"""Region contract value object for the dashboard workspace."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RegionSpec:
    """Mount region contract with sizing and overflow policies."""

    key: str
    family: str
    overflow: str
    sizing: str
