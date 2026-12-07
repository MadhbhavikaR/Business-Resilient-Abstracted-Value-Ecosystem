"""Character grid that the canvas draws into before it converts to styled text."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_glyphs import DOWN, LEFT, RIGHT, UP, CanvasGlyphs
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_PRIORITY = {CanvasLineStyle.DOTTED: 0, CanvasLineStyle.SOLID: 1, CanvasLineStyle.THICK: 2}


class CanvasGrid:
    """Grid of cells. A cell holds line flags, or a locked character.

    Line cells join with their neighbours. A locked cell shows its character
    and wins over any line flags. Each cell also has a drawing role that the
    theme turns into a style.
    """

    def __init__(self, width: int, height: int) -> None:
        """Create an empty grid.

        Args:
            width: Number of columns.
            height: Number of rows.
        """
        self.width = width
        self.height = height
        self._flags = [[0] * width for _ in range(height)]
        self._line: list[list[tuple[CanvasLineStyle, str] | None]] = [[None] * width for _ in range(height)]
        self._locked: list[list[tuple[str, str] | None]] = [[None] * width for _ in range(height)]

    def connect(self, points: list[tuple[int, int]], style: CanvasLineStyle, role: str) -> None:
        """Join consecutive points with line segments.

        Args:
            points: Polyline points. Each pair must share a row or a column.
            style: Stroke style of the segments.
            role: Drawing role of the segments.
        """
        for (x1, y1), (x2, y2) in zip(points, points[1:], strict=False):
            if x1 == x2 and y1 == y2:
                continue
            if y1 == y2:
                step = 1 if x2 > x1 else -1
                for x in range(x1, x2, step):
                    self._add_flag(x, y1, RIGHT if step > 0 else LEFT, style, role)
                    self._add_flag(x + step, y1, LEFT if step > 0 else RIGHT, style, role)
            elif x1 == x2:
                step = 1 if y2 > y1 else -1
                for y in range(y1, y2, step):
                    self._add_flag(x1, y, DOWN if step > 0 else UP, style, role)
                    self._add_flag(x1, y + step, UP if step > 0 else DOWN, style, role)
            else:
                raise ValueError(
                    f"segment {(x1, y1)}-{(x2, y2)} is not horizontal or vertical. "
                    "fix: connect points that share a row or a column."
                )

    def lock(self, x: int, y: int, char: str, role: str) -> None:
        """Set a cell to a fixed character. Cells outside the grid are ignored.

        Args:
            x: Column.
            y: Row.
            char: Character to show.
            role: Drawing role of the character.
        """
        if 0 <= x < self.width and 0 <= y < self.height:
            self._locked[y][x] = (char, role)

    def lock_text(self, x: int, y: int, text: str, role: str) -> None:
        """Set consecutive cells to the characters of a text.

        Args:
            x: Column of the first character.
            y: Row of the text.
            text: Text to show.
            role: Drawing role of the text.
        """
        if not 0 <= y < self.height:
            return
        offset = 0
        for cluster in CanvasText._clusters(text):
            width = CanvasText.width(cluster)
            if width == 0:
                if offset:
                    previous_x = x + offset - 1
                    if 0 <= previous_x < self.width:
                        previous = self._locked[y][previous_x]
                        if previous is not None:
                            self._locked[y][previous_x] = (previous[0] + cluster, role)
                continue
            self.lock(x + offset, y, cluster, role)
            for continuation in range(1, width):
                self.lock(x + offset + continuation, y, "", role)
            offset += width

    def rows(self, glyphs: CanvasGlyphs) -> list[list[tuple[str, str]]]:
        """Return each row as ``(character, role)`` pairs.

        Args:
            glyphs: Character set used for line cells.
        """
        out: list[list[tuple[str, str]]] = []
        for y in range(self.height):
            row: list[tuple[str, str]] = []
            for x in range(self.width):
                row.append(self._cell(x, y, glyphs))
            out.append(row)
        return out

    def _cell(self, x: int, y: int, glyphs: CanvasGlyphs) -> tuple[str, str]:
        """Return the character and role of one cell."""
        locked = self._locked[y][x]
        if locked is not None:
            return locked
        line = self._line[y][x]
        if line is None:
            return " ", ""
        style, role = line
        return glyphs.line(self._flags[y][x], style), role

    def _add_flag(self, x: int, y: int, flag: int, style: CanvasLineStyle, role: str) -> None:
        """Add one connection flag to a cell and keep the stronger stroke style."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        self._flags[y][x] |= flag
        current = self._line[y][x]
        if current is None or _PRIORITY[style] >= _PRIORITY[current[0]]:
            self._line[y][x] = (style, role)
