"""Box and line characters for Unicode and ASCII output."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_arrow_style import CanvasArrowStyle
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle

UP = 1
DOWN = 2
LEFT = 4
RIGHT = 8

_SOLID_UNICODE: dict[int, str] = {
    UP: "│",
    DOWN: "│",
    UP | DOWN: "│",
    LEFT: "─",
    RIGHT: "─",
    LEFT | RIGHT: "─",
    DOWN | RIGHT: "┌",
    DOWN | LEFT: "┐",
    UP | RIGHT: "└",
    UP | LEFT: "┘",
    UP | DOWN | RIGHT: "├",
    UP | DOWN | LEFT: "┤",
    DOWN | LEFT | RIGHT: "┬",
    UP | LEFT | RIGHT: "┴",
    UP | DOWN | LEFT | RIGHT: "┼",
}
_HEAVY_UNICODE: dict[int, str] = {
    UP: "┃",
    DOWN: "┃",
    UP | DOWN: "┃",
    LEFT: "━",
    RIGHT: "━",
    LEFT | RIGHT: "━",
    DOWN | RIGHT: "┏",
    DOWN | LEFT: "┓",
    UP | RIGHT: "┗",
    UP | LEFT: "┛",
    UP | DOWN | RIGHT: "┣",
    UP | DOWN | LEFT: "┫",
    DOWN | LEFT | RIGHT: "┳",
    UP | LEFT | RIGHT: "┻",
    UP | DOWN | LEFT | RIGHT: "╋",
}
_DOTTED_UNICODE: dict[int, str] = {
    **_SOLID_UNICODE,
    UP: "┆",
    DOWN: "┆",
    UP | DOWN: "┆",
    LEFT: "┄",
    RIGHT: "┄",
    LEFT | RIGHT: "┄",
}
_UNICODE_LINES: dict[CanvasLineStyle, dict[int, str]] = {
    CanvasLineStyle.SOLID: _SOLID_UNICODE,
    CanvasLineStyle.DOTTED: _DOTTED_UNICODE,
    CanvasLineStyle.THICK: _HEAVY_UNICODE,
}
_UNICODE_ARROWS: dict[CanvasArrowStyle, dict[str, str]] = {
    CanvasArrowStyle.FILLED: {"down": "▼", "up": "▲", "right": "▶", "left": "◀"},
    CanvasArrowStyle.OPEN: {"down": "▽", "up": "△", "right": "▷", "left": "◁"},
    CanvasArrowStyle.CHEVRON: {"down": "∨", "up": "∧", "right": "›", "left": "‹"},
}
_ASCII_ARROWS = {"down": "v", "up": "^", "right": ">", "left": "<"}
_UNICODE_BOX = ("─", "│", "┌", "┐", "└", "┘")
_UNICODE_ROUNDED = ("─", "│", "╭", "╮", "╰", "╯")
_UNICODE_HEAVY = ("━", "┃", "┏", "┓", "┗", "┛")
_ASCII_BOX = ("-", "|", "+", "+", "+", "+")
_ASCII_HEAVY = ("=", "#", "#", "#", "#", "#")


class CanvasGlyphs:
    """Characters for lines, arrows, and box borders.

    Each method returns one character or one set of border characters. The
    ASCII set uses only 7-bit characters.
    """

    def __init__(
        self,
        *,
        ascii_only: bool,
        arrow_style: CanvasArrowStyle = CanvasArrowStyle.FILLED,
    ) -> None:
        """Choose the Unicode or the ASCII character set.

        Args:
            ascii_only: True selects the ASCII set.
            arrow_style: Shape of Unicode arrowheads. ASCII uses directional ASCII equivalents.
        """
        self.ascii_only = ascii_only
        self.arrow_style = arrow_style

    def line(self, flags: int, style: CanvasLineStyle) -> str:
        """Return the character for a cell with the given connection flags.

        Args:
            flags: Bit set of ``UP``, ``DOWN``, ``LEFT``, and ``RIGHT``.
            style: Stroke style of the line.
        """
        if not flags:
            return " "
        if not self.ascii_only:
            return _UNICODE_LINES[style][flags]
        vertical = bool(flags & (UP | DOWN)) and not flags & (LEFT | RIGHT)
        horizontal = bool(flags & (LEFT | RIGHT)) and not flags & (UP | DOWN)
        h, v, j = _ASCII_CHARS[style]
        if vertical:
            return v
        if horizontal:
            return h
        return j

    def arrow(self, direction: str) -> str:
        """Return the arrowhead that points in a direction.

        Args:
            direction: One of ``down``, ``up``, ``right``, or ``left``.
        """
        arrows = _ASCII_ARROWS if self.ascii_only else _UNICODE_ARROWS[self.arrow_style]
        return arrows[direction]

    def box(self, *, rounded: bool, heavy: bool) -> tuple[str, str, str, str, str, str]:
        """Return the border characters as ``(h, v, tl, tr, bl, br)``.

        Args:
            rounded: True selects rounded corners. It has no effect on ASCII.
            heavy: True selects the heavy border used for the selected node.
        """
        if self.ascii_only:
            return _ASCII_HEAVY if heavy else _ASCII_BOX
        if heavy:
            return _UNICODE_HEAVY
        return _UNICODE_ROUNDED if rounded else _UNICODE_BOX


_ASCII_CHARS: dict[CanvasLineStyle, tuple[str, str, str]] = {
    CanvasLineStyle.SOLID: ("-", "|", "+"),
    CanvasLineStyle.DOTTED: (".", ":", "+"),
    CanvasLineStyle.THICK: ("=", "#", "#"),
}
