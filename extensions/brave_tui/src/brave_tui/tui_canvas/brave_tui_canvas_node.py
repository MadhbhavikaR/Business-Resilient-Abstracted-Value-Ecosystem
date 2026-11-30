"""Node of a parsed canvas diagram."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape


@dataclass
class CanvasNode:
    """One flowchart node.

    Attributes:
        node_id: Identifier used in Mermaid source and by the API.
        label: Display text. Its lines are split on ``\\n``.
        shape: Node shape.
        classes: Class names assigned with ``class`` or ``:::``.
        styles: Inline style properties from ``style`` statements.
        subgraph: Innermost subgraph id that contains the node, or None.
        line: One-based source line of the first declaration.
        metadata: Caller-supplied values. The parser never sets them.

    """

    node_id: str
    label: str
    shape: CanvasShape = CanvasShape.RECTANGLE
    classes: tuple[str, ...] = ()
    styles: dict[str, str] = field(default_factory=dict)
    subgraph: str | None = None
    line: int | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    @property
    def label_lines(self) -> tuple[str, ...]:
        """Return the label split into display lines."""
        return tuple(self.label.split("\n"))
