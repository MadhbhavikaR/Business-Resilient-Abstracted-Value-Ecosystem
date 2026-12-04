"""Arrowhead styles for Mermaid canvas edges."""

from __future__ import annotations

from enum import Enum


class CanvasArrowStyle(Enum):
    """Visual shape of a directional edge arrowhead."""

    FILLED = "filled"
    OPEN = "open"
    CHEVRON = "chevron"

    @classmethod
    def names(cls) -> tuple[str, ...]:
        """Return supported CLI values in declaration order."""
        return tuple(style.value for style in cls)
