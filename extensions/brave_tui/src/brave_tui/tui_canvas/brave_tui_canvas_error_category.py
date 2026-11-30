"""Failure categories for the canvas parser, layout, renderer, and input reader."""

from __future__ import annotations

from enum import Enum


class CanvasErrorCategory(Enum):
    """Category of a canvas failure. Each category has one exit status."""

    PARSE = ("MermaidParseError", 2)
    UNSUPPORTED = ("UnsupportedSyntaxError", 3)
    LAYOUT = ("LayoutError", 4)
    INPUT = ("InputError", 5)
    TERMINAL = ("TerminalSizeError", 6)
    ARGUMENT = ("ArgumentError", 7)

    @property
    def label(self) -> str:
        """Return the name printed before the message."""
        return self.value[0]

    @property
    def exit_code(self) -> int:
        """Return the process exit status for this category."""
        return self.value[1]
