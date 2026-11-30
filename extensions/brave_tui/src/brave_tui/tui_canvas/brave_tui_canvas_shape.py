"""Node shapes supported by the canvas."""

from __future__ import annotations

from enum import Enum


class CanvasShape(Enum):
    """Node shape. The value is the public shape name used in the model."""

    RECTANGLE = "rectangle"
    ROUNDED = "rounded"
    STADIUM = "stadium"
    DATABASE = "database"
    DIAMOND = "diamond"
    HEXAGON = "hexagon"

    @classmethod
    def from_open_token(cls, token: str) -> CanvasShape:
        """Return the shape for the opening bracket pair in Mermaid syntax.

        Args:
            token: Opening bracket text such as ``[``, ``(``, ``[(``.

        Raises:
            KeyError: The token has no shape.

        """
        return _OPEN_TOKENS[token]


_OPEN_TOKENS: dict[str, CanvasShape] = {
    "[": CanvasShape.RECTANGLE,
    "(": CanvasShape.ROUNDED,
    "([": CanvasShape.STADIUM,
    "[(": CanvasShape.DATABASE,
    "{": CanvasShape.DIAMOND,
    "{{": CanvasShape.HEXAGON,
}
