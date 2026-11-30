"""Stroke style of an edge."""

from __future__ import annotations

from enum import Enum


class CanvasLineStyle(Enum):
    """Edge stroke. Each style has a Unicode and an ASCII glyph set."""

    SOLID = "solid"
    DOTTED = "dotted"
    THICK = "thick"
