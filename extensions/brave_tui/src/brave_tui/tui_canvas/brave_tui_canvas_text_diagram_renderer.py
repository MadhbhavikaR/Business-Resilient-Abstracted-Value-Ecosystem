"""Text renderer for Mermaid families without graph geometry."""

from __future__ import annotations

from rich.text import Text

from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme


class CanvasTextDiagramRenderer:
    """Render semantic text rows with BRAVE theme roles and terminal-cell wrapping."""

    def render(
        self,
        diagram: CanvasTextDiagram,
        theme: CanvasTheme,
        *,
        width: int | None,
        wrap: bool,
    ) -> tuple[Text, ...]:
        """Return styled rows, wrapping or truncating each row to the requested width."""
        rendered: list[Text] = []
        for role, value in diagram.rows:
            if width is None:
                pieces = [value]
            elif wrap:
                pieces = CanvasText.wrap(value, width)
            else:
                pieces = [CanvasText.truncate(value, width)]
            for piece in pieces:
                rendered.append(Text(piece, style=theme.style(role), no_wrap=True, end=""))
        return tuple(rendered)
