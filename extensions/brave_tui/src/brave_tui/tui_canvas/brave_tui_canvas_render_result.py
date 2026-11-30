"""Rendered canvas lines and their metadata."""

from __future__ import annotations

import io
from dataclasses import dataclass

from rich.console import Console
from rich.text import Text

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel


@dataclass(frozen=True)
class CanvasRenderResult:
    """Output of one render.

    Attributes:
        lines: Styled text rows, top to bottom.
        detail: Detail level that fit the limits.
        warnings: Non-fatal notices from parsing, layout, or the service.

    """

    lines: tuple[Text, ...]
    detail: CanvasDetailLevel
    warnings: tuple[str, ...] = ()

    @property
    def height(self) -> int:
        """Return the number of rows."""
        return len(self.lines)

    @property
    def width(self) -> int:
        """Return the widest row in cells."""
        return max((line.cell_len for line in self.lines), default=0)

    def to_plain(self) -> str:
        """Return the rows as plain text with no styling."""
        return "\n".join(line.plain for line in self.lines)

    def to_ansi(self) -> str:
        """Return the rows with ANSI color and style codes."""
        buffer = io.StringIO()
        console = Console(
            file=buffer,
            force_terminal=True,
            color_system="truecolor",
            width=max(self.width, 1),
        )
        for line in self.lines:
            console.print(line, soft_wrap=True)
        return buffer.getvalue().rstrip("\n")
