"""Dispatch supported Mermaid source to BRAVE-owned diagram parsers."""

from __future__ import annotations

import re

from lark import Lark
from lark.exceptions import UnexpectedInput

from brave_tui.tui_canvas.brave_tui_canvas_grammar import STATEMENT_GRAMMAR
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram
from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_node_ref import CanvasNodeRef
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_subgraph import CanvasSubgraph
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText
from brave_tui.tui_canvas.brave_tui_canvas_transformer import CanvasChainTransformer

_HEADER = re.compile(r"^(flowchart|graph)(?:\s+(\S+))?$")
_SUBGRAPH_BRACKETS = re.compile(r'^(\S+?)\s*\[\s*"?(.*?)"?\s*\]$')
_UNSUPPORTED_TYPES = frozenset(
    {
        "pie",
        "journey",
        "gitGraph",
        "quadrantChart",
        "requirementDiagram",
        "sankey",
        "xychart-beta",
        "packet-beta",
        "radar-beta",
        "treemap-beta",
    }
)
_EDGE_KINDS: dict[str, tuple[CanvasLineStyle, bool]] = {
    "-->": (CanvasLineStyle.SOLID, True),
    "---": (CanvasLineStyle.SOLID, False),
    "-.->": (CanvasLineStyle.DOTTED, True),
    "-.-": (CanvasLineStyle.DOTTED, False),
    "==>": (CanvasLineStyle.THICK, True),
    "===": (CanvasLineStyle.THICK, False),
}
_EDGE_FIX = (
    "Use node syntax such as A[Label] and edge syntax such as A --> B, "
    "A -.-> B, or A ==> B. Write one statement for each line."
)


class CanvasParser:
    """Parse supported Mermaid source into graph, sequence, or text-only models.

    Each instance builds the flowchart grammar once and imports specialized
    parsers only when the corresponding diagram family is requested.
    """

    def __init__(self) -> None:
        """Build the statement grammar."""
        self._grammar = Lark(STATEMENT_GRAMMAR, parser="lalr", lexer="contextual", start="start")

    def parse(self, source: str) -> CanvasDiagram | CanvasSequenceDiagram | CanvasTextDiagram:
        """Return the diagram that ``source`` describes.

        Args:
            source: Mermaid diagram text.

        Raises:
            CanvasError: The source has a syntax error or an unsupported diagram type.

        """
        diagram = CanvasDiagram(source=source)
        statements = self._statements(source)
        if not statements:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "the source is empty",
                fix="Start the source with 'flowchart TB' and add at least one edge.",
            )
        header_line, header_text, _ = statements[0]
        from brave_tui.tui_canvas.brave_tui_canvas_state_parser import CanvasStateParser

        if CanvasStateParser.accepts(header_text):
            return CanvasStateParser().parse(source)
        from brave_tui.tui_canvas.brave_tui_canvas_er_parser import CanvasErParser

        if CanvasErParser.accepts(header_text):
            return CanvasErParser().parse(source)
        from brave_tui.tui_canvas.brave_tui_canvas_class_parser import CanvasClassParser

        if CanvasClassParser.accepts(header_text):
            return CanvasClassParser().parse(source)
        from brave_tui.tui_canvas.brave_tui_canvas_sequence_parser import CanvasSequenceParser

        if CanvasSequenceParser.accepts(header_text):
            return CanvasSequenceParser().parse(source)
        from brave_tui.tui_canvas.brave_tui_canvas_mindmap_parser import CanvasMindmapParser

        if CanvasMindmapParser.accepts(header_text):
            return CanvasMindmapParser().parse(source)
        if header_text == "architecture-beta":
            from brave_tui.tui_canvas.brave_tui_canvas_architecture_parser import CanvasArchitectureParser

            return CanvasArchitectureParser().parse(source)
        if header_text == "block-beta":
            from brave_tui.tui_canvas.brave_tui_canvas_block_parser import CanvasBlockParser

            return CanvasBlockParser().parse(source)
        if header_text.casefold() in {"timeline", "gantt", "kanban"}:
            from brave_tui.tui_canvas.brave_tui_canvas_text_diagram_parser import CanvasTextDiagramParser

            return CanvasTextDiagramParser().parse(source)
        self._read_header(diagram, header_text, header_line)

        open_subgraphs: list[tuple[str, int]] = []
        class_assignments: list[tuple[int, list[str], str]] = []
        style_assignments: list[tuple[int, list[str], dict[str, str]]] = []
        for line, text, offset in statements[1:]:
            keyword = text.split(None, 1)[0]
            if keyword == "subgraph":
                self._open_subgraph(diagram, text, line, open_subgraphs)
            elif keyword == "end":
                self._close_subgraph(text, line, open_subgraphs)
            elif keyword == "direction":
                self._direction_in_subgraph(diagram, text, line)
            elif keyword == "classDef":
                name, props = self._class_def(text, line)
                diagram.class_defs[name] = props
            elif keyword == "class":
                parts = text.split(None, 2)
                if len(parts) != 3:
                    raise CanvasError(
                        CanvasErrorCategory.PARSE,
                        "class statement needs node ids and a class name",
                        line=line,
                        excerpt=text,
                        fix="Write the statement as 'class A,B className'.",
                    )
                class_assignments.append((line, parts[1].split(","), parts[2].strip()))
            elif keyword == "style":
                parts = text.split(None, 2)
                if len(parts) != 3:
                    raise CanvasError(
                        CanvasErrorCategory.PARSE,
                        "style statement needs a node id and properties",
                        line=line,
                        excerpt=text,
                        fix="Write the statement as 'style A fill:#f9f'.",
                    )
                style_assignments.append((line, parts[1].split(","), self._props(parts[2], line)))
            else:
                self._chain(diagram, text, line, offset, open_subgraphs)

        if open_subgraphs:
            sid, line = open_subgraphs[-1]
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"subgraph {sid!r} is not closed",
                line=line,
                fix="Add an 'end' line after the last statement of the subgraph.",
            )
        self._apply_class_and_style(diagram, class_assignments, style_assignments)
        return diagram

    @staticmethod
    def _statements(source: str) -> list[tuple[int, str, int]]:
        """Return ``(line, text, indent)`` for every non-blank, non-comment line."""
        statements: list[tuple[int, str, int]] = []
        for number, raw in enumerate(source.splitlines(), start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("%%"):
                continue
            indent = len(raw) - len(raw.lstrip())
            statements.append((number, stripped, indent))
        return statements

    def _read_header(self, diagram: CanvasDiagram, text: str, line: int) -> None:
        """Set the flow direction from the header line."""
        match = _HEADER.match(text)
        if match is None:
            first = text.split(None, 1)[0]
            if first in _UNSUPPORTED_TYPES:
                raise CanvasError(
                    CanvasErrorCategory.UNSUPPORTED,
                    f"diagram type {first!r} is not supported",
                    line=line,
                    excerpt=text,
                    fix="Use a flowchart or graph header such as 'flowchart LR'.",
                )
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a flowchart or graph header",
                line=line,
                excerpt=text,
                fix="Start the source with 'flowchart TB' or 'graph LR'.",
            )
        if match.group(2):
            diagram.direction = CanvasDirection.parse(match.group(2), line=line)

    def _open_subgraph(
        self,
        diagram: CanvasDiagram,
        text: str,
        line: int,
        open_subgraphs: list[tuple[str, int]],
    ) -> None:
        """Start a subgraph and make it the scope for following nodes."""
        rest = text[len("subgraph") :].strip()
        if not rest:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "subgraph has no name",
                line=line,
                excerpt=text,
                fix="Write the statement as 'subgraph name' or 'subgraph id[\"Title\"]'.",
            )
        bracket = _SUBGRAPH_BRACKETS.match(rest)
        if bracket:
            sid, title = bracket.group(1), bracket.group(2)
        else:
            sid = title = rest.strip('"')
        if sid in diagram.subgraphs:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"subgraph {sid!r} is declared twice",
                line=line,
                excerpt=text,
                fix="Give each subgraph a unique id.",
            )
        parent = open_subgraphs[-1][0] if open_subgraphs else None
        diagram.subgraphs[sid] = CanvasSubgraph(
            subgraph_id=sid,
            title=CanvasText.sanitize(title) or sid,
            parent=parent,
            line=line,
        )
        open_subgraphs.append((sid, line))

    @staticmethod
    def _close_subgraph(text: str, line: int, open_subgraphs: list[tuple[str, int]]) -> None:
        """Close the innermost open subgraph."""
        if text != "end":
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "unexpected text after 'end'",
                line=line,
                excerpt=text,
                fix="Write 'end' alone on its line.",
            )
        if not open_subgraphs:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "'end' has no matching subgraph",
                line=line,
                fix="Remove this 'end' or add a 'subgraph' line before it.",
            )
        open_subgraphs.pop()

    @staticmethod
    def _direction_in_subgraph(diagram: CanvasDiagram, text: str, line: int) -> None:
        """Validate a ``direction`` statement and warn that it is ignored."""
        parts = text.split(None, 1)
        if len(parts) != 2:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "direction statement has no direction",
                line=line,
                excerpt=text,
                fix="Write the statement as 'direction LR'.",
            )
        CanvasDirection.parse(parts[1], line=line)
        diagram.warnings.append(
            f"line {line}: 'direction' inside a subgraph is ignored; the flow direction comes from the header"
        )

    def _class_def(self, text: str, line: int) -> tuple[str, dict[str, str]]:
        """Return the class name and its properties from a ``classDef`` line."""
        parts = text.split(None, 2)
        if len(parts) != 3:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "classDef needs a name and properties",
                line=line,
                excerpt=text,
                fix="Write the statement as 'classDef name fill:#f9f'.",
            )
        return parts[1], self._props(parts[2], line)

    @staticmethod
    def _props(text: str, line: int) -> dict[str, str]:
        """Parse ``name:value,name:value`` into a dictionary."""
        props: dict[str, str] = {}
        for item in text.split(","):
            key, sep, value = item.partition(":")
            if not sep or not key.strip():
                raise CanvasError(
                    CanvasErrorCategory.PARSE,
                    f"style property {item.strip()!r} must use name:value",
                    line=line,
                    fix="Write each style property as name:value, for example fill:#f9f.",
                )
            props[key.strip()] = value.strip()
        return props

    def _chain(
        self,
        diagram: CanvasDiagram,
        text: str,
        line: int,
        indent: int,
        open_subgraphs: list[tuple[str, int]],
    ) -> None:
        """Parse one node and edge statement and add it to the diagram."""
        try:
            tree = self._grammar.parse(text)
        except UnexpectedInput as exc:
            column = exc.column + indent if exc.column else None
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "unexpected text in statement",
                line=line,
                column=column,
                excerpt=CanvasText.sanitize(text),
                fix=_EDGE_FIX,
            ) from exc
        chain = CanvasChainTransformer().transform(tree)
        scope = open_subgraphs[-1][0] if open_subgraphs else None
        for ref in chain.nodes:
            self._ensure_node(diagram, ref, line, scope)
        for index, edge_ref in enumerate(chain.edges):
            style, arrow = _EDGE_KINDS[edge_ref.operator]
            label = CanvasText.sanitize(edge_ref.label) if edge_ref.label else None
            diagram.edges.append(
                CanvasEdge(
                    index=len(diagram.edges),
                    source=chain.nodes[index].node_id,
                    target=chain.nodes[index + 1].node_id,
                    label=label or None,
                    style=style,
                    arrow=arrow,
                    line=line,
                )
            )

    @staticmethod
    def _ensure_node(
        diagram: CanvasDiagram,
        ref: CanvasNodeRef,
        line: int,
        scope: str | None,
    ) -> None:
        """Create the node on first use. Later labels and shapes update it."""
        node = diagram.nodes.get(ref.node_id)
        if node is None:
            label = CanvasText.sanitize(ref.label) if ref.label is not None else ""
            node = CanvasNode(
                node_id=ref.node_id,
                label=label or ref.node_id,
                shape=ref.shape,
                subgraph=scope,
                line=line,
            )
            diagram.nodes[ref.node_id] = node
            if scope is not None:
                diagram.subgraphs[scope].members.append(ref.node_id)
        elif ref.label is not None:
            node.label = CanvasText.sanitize(ref.label) or ref.node_id
            node.shape = ref.shape
        if ref.class_name and ref.class_name not in node.classes:
            node.classes = (*node.classes, ref.class_name)

    @staticmethod
    def _apply_class_and_style(
        diagram: CanvasDiagram,
        class_assignments: list[tuple[int, list[str], str]],
        style_assignments: list[tuple[int, list[str], dict[str, str]]],
    ) -> None:
        """Apply ``class`` and ``style`` statements after all nodes exist."""
        for line, ids, name in class_assignments:
            for node_id in ids:
                node = diagram.nodes.get(node_id.strip())
                if node is None:
                    diagram.warnings.append(f"line {line}: class target {node_id.strip()!r} is not a node")
                    continue
                if name not in node.classes:
                    node.classes = (*node.classes, name)
        for line, ids, props in style_assignments:
            for node_id in ids:
                node = diagram.nodes.get(node_id.strip())
                if node is None:
                    diagram.warnings.append(f"line {line}: style target {node_id.strip()!r} is not a node")
                    continue
                node.styles.update(props)
