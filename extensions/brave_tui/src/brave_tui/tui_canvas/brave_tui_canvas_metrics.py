"""Size and text of one node at a detail level."""

from __future__ import annotations

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_MAX_INITIALS = 4


class CanvasMetrics:
    """Compute node text and box size for one render."""

    def __init__(
        self,
        detail: CanvasDetailLevel,
        *,
        wrap_width: int = 24,
        wrap: bool = True,
        padding: int = 1,
    ) -> None:
        """Store the render settings."""
        if wrap_width < 1:
            raise ValueError("wrap_width must be at least 1. fix: pass a width of 1 or more.")
        if padding < 0:
            raise ValueError("padding must be zero or greater. fix: pass a non-negative padding value.")
        self.detail = detail
        self.wrap_width = wrap_width
        self.wrap = wrap
        self.padding = padding

    @property
    def is_row(self) -> bool:
        """Return True when nodes draw as a single text row."""
        return self.detail in (CanvasDetailLevel.OVERVIEW, CanvasDetailLevel.COMPACT)

    def lines(self, node: CanvasNode) -> list[str]:
        """Return the text lines drawn for a node."""
        if self.detail is CanvasDetailLevel.OVERVIEW:
            return [f"[{self._initials(node)}]"]
        if self.detail is CanvasDetailLevel.COMPACT:
            first = node.label_lines[0]
            return [f"[{CanvasText.truncate(first, self.wrap_width)}]"]
        body = self._fit(node.label_lines)
        if self.detail is CanvasDetailLevel.NORMAL:
            return body
        extra = [f"id: {node.node_id}", f"shape: {node.shape.value}"]
        if node.classes:
            extra.append("class: " + ", ".join(node.classes))
        return body + self._fit(tuple(extra))

    def size(self, node: CanvasNode) -> tuple[int, int]:
        """Return the width and height of a node in cells."""
        lines = self.lines(node)
        if self.is_row:
            return CanvasText.width(lines[0]), 1
        inner = max(CanvasText.width(line) for line in lines)
        return inner + 2 * self.padding + 2, len(lines) + 2

    def _fit(self, lines: tuple[str, ...]) -> list[str]:
        """Wrap or cut each line to the label width."""
        out: list[str] = []
        for line in lines:
            if self.wrap:
                out.extend(CanvasText.wrap(line, self.wrap_width))
            else:
                out.append(CanvasText.truncate(line, self.wrap_width))
        return out or [""]

    @staticmethod
    def _initials(node: CanvasNode) -> str:
        """Return the first letter of each word in the label, or the id prefix."""
        words = node.label.split()
        initials = "".join(word[0] for word in words)[:_MAX_INITIALS]
        return initials or node.node_id[:_MAX_INITIALS]
