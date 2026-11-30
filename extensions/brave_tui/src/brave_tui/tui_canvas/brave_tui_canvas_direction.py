"""Flow direction of a Mermaid flowchart."""

from __future__ import annotations

from enum import Enum

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory


class CanvasDirection(Enum):
    """Mermaid flow direction. TD is an alias for TB."""

    TB = "TB"
    BT = "BT"
    LR = "LR"
    RL = "RL"

    @classmethod
    def parse(cls, text: str, *, line: int | None = None) -> CanvasDirection:
        """Return the direction for a Mermaid token.

        Args:
            text: Token such as ``LR``, ``TD``, or ``TB``.
            line: Source line used in the error message.

        Raises:
            CanvasError: The token is not a known direction.

        """
        token = text.strip().upper()
        if token == "TD":
            token = "TB"
        for member in cls:
            if member.value == token:
                return member
        raise CanvasError(
            CanvasErrorCategory.PARSE,
            f"unknown flow direction {text!r}",
            line=line,
            fix="Use one of TB, TD, BT, LR, or RL in the flowchart header.",
        )

    @property
    def is_horizontal(self) -> bool:
        """Return True when ranks run left to right or right to left."""
        return self in (CanvasDirection.LR, CanvasDirection.RL)

    @property
    def is_mirrored(self) -> bool:
        """Return True when the layout runs against the natural reading order."""
        return self in (CanvasDirection.BT, CanvasDirection.RL)
