"""Parser for Mermaid ``classDiagram`` source into a ``CanvasDiagram``."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_HEADER = re.compile(r"^classDiagram$")
_RELATION_OPS: dict[str, tuple[CanvasLineStyle, bool]] = {
    "<|--": (CanvasLineStyle.SOLID, True),
    "<|..": (CanvasLineStyle.DOTTED, True),
    "*--": (CanvasLineStyle.SOLID, False),
    "--*": (CanvasLineStyle.SOLID, False),
    "o--": (CanvasLineStyle.SOLID, False),
    "--o": (CanvasLineStyle.SOLID, False),
    "-->": (CanvasLineStyle.SOLID, True),
    "--": (CanvasLineStyle.SOLID, False),
    "..>": (CanvasLineStyle.DOTTED, True),
    "..|>": (CanvasLineStyle.DOTTED, True),
    "..": (CanvasLineStyle.DOTTED, False),
}
_RELATION = re.compile(
    r'^(\w+)\s+(?:"[^"]*"\s+)?('
    + "|".join(re.escape(op) for op in sorted(_RELATION_OPS, key=len, reverse=True))
    + r')\s+(?:"[^"]*"\s+)?(\w+)\s*(?::\s*(.*))?$'
)
_CLASS_BLOCK = re.compile(r"^class\s+(\w+)\s*\{$")
_CLASS = re.compile(r"^class\s+(\w+)$")
_MEMBER = re.compile(r"^(\w+)\s*:\s*(.*)$")
_DIRECTION = re.compile(r"^direction\s+(\w+)$")
_FIX = (
    "Write one statement for each line, for example 'Animal <|-- Duck', "
    "'class Animal {' with a closing '}', or 'Animal : +int age'."
)


class CanvasClassParser:
    """Parse Mermaid ``classDiagram`` source.

    Each class becomes a node. Its label holds the class name followed by its
    member lines. Each relation becomes an edge that keeps the written order.
    """

    @staticmethod
    def accepts(header: str) -> bool:
        """Return True when a header line starts a class diagram."""
        return _HEADER.match(header) is not None

    def parse(self, source: str) -> CanvasDiagram:
        """Return the diagram that ``source`` describes.

        Args:
            source: Mermaid class diagram text.

        Raises:
            CanvasError: The source has a syntax error or no header line.

        """
        diagram = CanvasDiagram(source=source)
        statements = [
            (number, raw.strip())
            for number, raw in enumerate(source.splitlines(), start=1)
            if raw.strip() and not raw.strip().startswith("%%")
        ]
        if not statements or not self.accepts(statements[0][1]):
            line = statements[0][0] if statements else None
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a classDiagram header",
                line=line,
                fix="Start the source with 'classDiagram'.",
            )

        block: tuple[str, int] | None = None
        for line, text in statements[1:]:
            if block is not None:
                name, _ = block
                if text == "}":
                    block = None
                else:
                    self._add_member(diagram, name, text, line)
                continue
            opened = _CLASS_BLOCK.match(text)
            if opened:
                name = opened.group(1)
                self._ensure_class(diagram, name, line)
                block = (name, line)
                continue
            direction = _DIRECTION.match(text)
            if direction:
                diagram.direction = CanvasDirection.parse(direction.group(1), line=line)
                continue
            relation = _RELATION.match(text)
            if relation:
                self._relation(diagram, relation, line)
                continue
            declared = _CLASS.match(text)
            if declared:
                self._ensure_class(diagram, declared.group(1), line)
                continue
            member = _MEMBER.match(text)
            if member:
                self._add_member(diagram, member.group(1), member.group(2), line)
                continue
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "unexpected text in class diagram statement",
                line=line,
                excerpt=text,
                fix=_FIX,
            )

        if block is not None:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"class {block[0]!r} is not closed",
                line=block[1],
                fix="Add a '}' line after the last member of the class.",
            )
        return diagram

    @staticmethod
    def _ensure_class(diagram: CanvasDiagram, name: str, line: int) -> None:
        """Create a class node when it does not exist yet."""
        if name not in diagram.nodes:
            diagram.nodes[name] = CanvasNode(node_id=name, label=name, line=line)

    def _add_member(self, diagram: CanvasDiagram, name: str, member: str, line: int) -> None:
        """Append one member line to a class label."""
        self._ensure_class(diagram, name, line)
        node = diagram.nodes[name]
        node.label = "\n".join([*node.label_lines, CanvasText.sanitize(member)])

    def _relation(self, diagram: CanvasDiagram, match: re.Match[str], line: int) -> None:
        """Add the nodes and the edge for one relation line."""
        left, operator, right, description = match.groups()
        self._ensure_class(diagram, left, line)
        self._ensure_class(diagram, right, line)
        style, arrow = _RELATION_OPS[operator]
        label = CanvasText.sanitize(description or "") or None
        diagram.edges.append(
            CanvasEdge(
                index=len(diagram.edges),
                source=left,
                target=right,
                label=label,
                style=style,
                arrow=arrow,
                line=line,
            )
        )
