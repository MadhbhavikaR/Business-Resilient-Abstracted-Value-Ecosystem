"""Parser for Mermaid ``stateDiagram-v2`` source into a ``CanvasDiagram``."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_line_style import CanvasLineStyle
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_shape import CanvasShape
from brave_tui.tui_canvas.brave_tui_canvas_subgraph import CanvasSubgraph
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_HEADER = re.compile(r"^stateDiagram(-v2)?$")
_TRANSITION = re.compile(r"^(\[\*\]|\w+)\s*-->\s*(\[\*\]|\w+)\s*(?::\s*(.*))?$")
_ALIAS = re.compile(r'^state\s+"([^"]*)"\s+as\s+(\w+)$')
_COMPOSITE_OPEN = re.compile(r"^state\s+(\w+)\s*\{$")
_DECLARATION = re.compile(r"^state\s+(\w+)$")
_DESCRIPTION = re.compile(r"^(\w+)\s*:\s*(.*)$")
_DIRECTION = re.compile(r"^direction\s+(\w+)$")
_START_LABEL = "●"
_END_LABEL = "◉"
_FIX = (
    "Write one statement for each line, for example 'A --> B : event', "
    "'[*] --> A', or 'state Name {' with a closing '}'."
)


class CanvasStateParser:
    """Parse Mermaid ``stateDiagram-v2`` source.

    Each composite state becomes a subgraph. Each ``[*]`` becomes a start or
    end node inside its enclosing scope.
    """

    @staticmethod
    def accepts(header: str) -> bool:
        """Return True when a header line starts a state diagram."""
        return _HEADER.match(header) is not None

    def parse(self, source: str) -> CanvasDiagram:
        """Return the diagram that ``source`` describes.

        Args:
            source: Mermaid state diagram text.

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
                "expected a stateDiagram-v2 header",
                line=line,
                fix="Start the source with 'stateDiagram-v2'.",
            )

        scopes: list[str] = []
        in_note = False
        for line, text in statements[1:]:
            if in_note:
                in_note = text != "end note"
                continue
            if text.startswith("note "):
                in_note = ":" not in text
                diagram.warnings.append(f"line {line}: 'note' is not drawn in the canvas")
                continue
            scope = scopes[-1] if scopes else None
            if text == "}":
                if not scopes:
                    raise CanvasError(
                        CanvasErrorCategory.PARSE,
                        "'}' has no matching composite state",
                        line=line,
                        excerpt=text,
                        fix="Remove this '}' or add a 'state Name {' line before it.",
                    )
                scopes.pop()
                continue
            composite = _COMPOSITE_OPEN.match(text)
            if composite:
                sid = composite.group(1)
                self._add_subgraph(diagram, sid, scope, line)
                scopes.append(sid)
                continue
            direction = _DIRECTION.match(text)
            if direction:
                self._set_direction(diagram, direction.group(1), line, scope)
                continue
            self._statement(diagram, text, line, scope)

        if scopes:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"composite state {scopes[-1]!r} is not closed",
                line=None,
                fix="Add a '}' line after the last statement of the composite state.",
            )
        return diagram

    def _statement(self, diagram: CanvasDiagram, text: str, line: int, scope: str | None) -> None:
        """Parse one transition, state declaration, or description line."""
        transition = _TRANSITION.match(text)
        if transition:
            source_id = self._endpoint(diagram, transition.group(1), line, scope, is_start=True)
            target_id = self._endpoint(diagram, transition.group(2), line, scope, is_start=False)
            label = CanvasText.sanitize(transition.group(3) or "") or None
            diagram.edges.append(
                CanvasEdge(
                    index=len(diagram.edges),
                    source=source_id,
                    target=target_id,
                    label=label,
                    style=CanvasLineStyle.SOLID,
                    arrow=True,
                    line=line,
                )
            )
            return
        alias = _ALIAS.match(text)
        if alias:
            self._add_node(diagram, alias.group(2), CanvasText.sanitize(alias.group(1)), scope, line)
            return
        declaration = _DECLARATION.match(text)
        if declaration:
            self._add_node(diagram, declaration.group(1), declaration.group(1), scope, line)
            return
        description = _DESCRIPTION.match(text)
        if description:
            self._add_node(
                diagram, description.group(1), CanvasText.sanitize(description.group(2)), scope, line
            )
            return
        raise CanvasError(
            CanvasErrorCategory.PARSE,
            "unexpected text in state diagram statement",
            line=line,
            excerpt=text,
            fix=_FIX,
        )

    def _endpoint(
        self,
        diagram: CanvasDiagram,
        name: str,
        line: int,
        scope: str | None,
        *,
        is_start: bool,
    ) -> str:
        """Return the node id for a transition endpoint, creating the node if needed."""
        if name in diagram.subgraphs:
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                f"transition to composite state {name!r} is not supported",
                line=line,
                excerpt=name,
                fix="Point the transition at a state inside the composite state, for example 'X --> "
                + name
                + "_inner'.",
            )
        if name != "[*]":
            self._add_node(diagram, name, name, scope, line)
            return name
        node_id = f"__{'start' if is_start else 'end'}_{scope or 'root'}"
        label = _START_LABEL if is_start else _END_LABEL
        self._add_node(diagram, node_id, label, scope, line, shape=CanvasShape.ROUNDED)
        return node_id

    @staticmethod
    def _add_node(
        diagram: CanvasDiagram,
        node_id: str,
        label: str,
        scope: str | None,
        line: int,
        shape: CanvasShape = CanvasShape.RECTANGLE,
    ) -> None:
        """Create a node on first use. A later label or description updates it."""
        node = diagram.nodes.get(node_id)
        if node is None:
            diagram.nodes[node_id] = CanvasNode(
                node_id=node_id,
                label=label or node_id,
                shape=shape,
                subgraph=scope,
                line=line,
            )
            if scope is not None:
                diagram.subgraphs[scope].members.append(node_id)
            return
        if label and node_id not in diagram.subgraphs:
            node.label = label
        if shape is not CanvasShape.RECTANGLE:
            node.shape = shape

    @staticmethod
    def _add_subgraph(diagram: CanvasDiagram, sid: str, parent: str | None, line: int) -> None:
        """Create the subgraph for a composite state."""
        if sid in diagram.subgraphs:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"composite state {sid!r} is declared twice",
                line=line,
                fix="Give each composite state a unique name.",
            )
        diagram.subgraphs[sid] = CanvasSubgraph(subgraph_id=sid, title=sid, parent=parent, line=line)

    @staticmethod
    def _set_direction(diagram: CanvasDiagram, name: str, line: int, scope: str | None) -> None:
        """Apply the top-level direction. Inside a composite state it is ignored with a warning."""
        direction = CanvasDirection.parse(name, line=line)
        if scope is None:
            diagram.direction = direction
            return
        diagram.warnings.append(
            f"line {line}: 'direction' inside a composite state is ignored; "
            "the flow direction comes from the header"
        )
