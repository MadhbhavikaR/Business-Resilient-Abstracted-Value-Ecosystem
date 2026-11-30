"""Parser for Mermaid ``erDiagram`` source into a ``CanvasDiagram``."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_HEADER = re.compile(r"^erDiagram$")
_CARDINALITY = r"[|}{o][|}{o]"
_RELATION = re.compile(rf"^(\w+)\s+({_CARDINALITY})(--|\.\.)({_CARDINALITY})\s+(\w+)\s*(?::\s*(.*))?$")
_ENTITY_BLOCK = re.compile(r"^(\w+)\s*\{$")
_ENTITY = re.compile(r"^(\w+)$")
_FIX = (
    "Write one statement for each line, for example 'CUSTOMER ||--o{ ORDER : places' "
    "or 'CUSTOMER {' with a closing '}'."
)


class CanvasErParser:
    """Parse Mermaid ``erDiagram`` source.

    Each entity becomes a node. Its label holds the entity name followed by
    its attribute lines. Each relationship becomes an edge. ``--`` draws a
    solid line and ``..`` draws a dotted line.
    """

    @staticmethod
    def accepts(header: str) -> bool:
        """Return True when a header line starts an entity relationship diagram."""
        return _HEADER.match(header) is not None

    def parse(self, source: str) -> CanvasDiagram:
        """Return the diagram that ``source`` describes.

        Args:
            source: Mermaid entity relationship diagram text.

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
                "expected an erDiagram header",
                line=line,
                fix="Start the source with 'erDiagram'.",
            )

        block: tuple[str, int, list[str]] | None = None
        for line, text in statements[1:]:
            if block is not None:
                name, start, attributes = block
                if text == "}":
                    self._set_entity(diagram, name, attributes, start)
                    block = None
                else:
                    attributes.append(CanvasText.sanitize(text))
                continue
            opened = _ENTITY_BLOCK.match(text)
            if opened:
                block = (opened.group(1), line, [])
                continue
            relation = _RELATION.match(text)
            if relation:
                self._relation(diagram, relation, line)
                continue
            entity = _ENTITY.match(text)
            if entity:
                self._set_entity(diagram, entity.group(1), [], line)
                continue
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "unexpected text in entity relationship statement",
                line=line,
                excerpt=text,
                fix=_FIX,
            )

        if block is not None:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"entity {block[0]!r} is not closed",
                line=block[1],
                fix="Add a '}' line after the last attribute of the entity.",
            )
        return diagram

    @staticmethod
    def _set_entity(diagram: CanvasDiagram, name: str, attributes: list[str], line: int) -> None:
        """Create or update an entity node with its attribute lines."""
        label = "\n".join([name, *attributes])
        node = diagram.nodes.get(name)
        if node is None:
            diagram.nodes[name] = CanvasNode(node_id=name, label=label, line=line)
        elif attributes:
            node.label = label

    @staticmethod
    def _relation(diagram: CanvasDiagram, match: re.Match[str], line: int) -> None:
        """Add the nodes and the edge for one relationship line."""
        left, left_card, connector, right_card, right, description = match.groups()
        for name in (left, right):
            if name not in diagram.nodes:
                diagram.nodes[name] = CanvasNode(node_id=name, label=name, line=line)
        style = CanvasLineStyle.SOLID if connector == "--" else CanvasLineStyle.DOTTED
        marks = f"{left_card}{connector}{right_card}"
        label = " ".join(part for part in (marks, CanvasText.sanitize(description or "")) if part)
        diagram.edges.append(
            CanvasEdge(
                index=len(diagram.edges),
                source=left,
                target=right,
                label=label or None,
                style=style,
                arrow=False,
                line=line,
            )
        )
