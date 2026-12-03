"""Parser for the indented Mermaid mindmap syntax."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_text import CanvasText

_LABEL_SHAPES = (
    re.compile(r"^\(\((.*)\)\)$"),
    re.compile(r"^\{\{(.*)\}\}$"),
    re.compile(r"^\((.*)\)$"),
    re.compile(r"^\[(.*)\]$"),
    re.compile(r"^\{(.*)\}$"),
)
_SLUG = re.compile(r"[^a-z0-9]+")


class CanvasMindmapParser:
    """Parse Mermaid mindmap indentation into BRAVE's graph model."""

    @staticmethod
    def accepts(header: str) -> bool:
        """Return True when the header starts a mindmap."""
        return header.split(None, 1)[0].casefold() == "mindmap" if header.strip() else False

    def parse(self, source: str) -> CanvasDiagram:
        """Return a graph model with one stable id per mindmap label."""
        lines = source.splitlines()
        header_index = next(
            (index for index, line in enumerate(lines) if line.strip() and not line.strip().startswith("%%")),
            None,
        )
        if header_index is None or not self.accepts(lines[header_index].strip()):
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a mindmap header",
                fix="Start the source with 'mindmap' and indent child nodes below the root.",
            )
        diagram = CanvasDiagram(source=source)
        stack: list[tuple[int, str]] = []
        used_ids: set[str] = set()
        for line_number, raw in enumerate(lines[header_index + 1 :], start=header_index + 2):
            stripped = raw.strip()
            if not stripped or stripped.startswith("%%"):
                continue
            indent = len(raw.expandtabs(4)) - len(raw.expandtabs(4).lstrip())
            label = self._label(stripped)
            if not label:
                raise CanvasError(
                    CanvasErrorCategory.PARSE,
                    "mindmap node has an empty label",
                    line=line_number,
                    excerpt=stripped,
                    fix="Add text between the node shape markers.",
                )
            while stack and stack[-1][0] >= indent:
                stack.pop()
            if not stack and diagram.nodes:
                raise CanvasError(
                    CanvasErrorCategory.PARSE,
                    "mindmap nodes must form one indented tree",
                    line=line_number,
                    excerpt=stripped,
                    fix="Indent each child node farther than its parent.",
                )
            node_id = self._node_id(label, used_ids)
            diagram.nodes[node_id] = CanvasNode(node_id=node_id, label=label, line=line_number)
            if stack:
                parent_id = stack[-1][1]
                diagram.edges.append(
                    CanvasEdge(
                        index=len(diagram.edges),
                        source=parent_id,
                        target=node_id,
                        line=line_number,
                    )
                )
            stack.append((indent, node_id))
        if not diagram.nodes:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "mindmap has no root node",
                fix="Add a root label on the line after 'mindmap'.",
            )
        return diagram

    @staticmethod
    def _label(value: str) -> str:
        """Remove one supported Mermaid mindmap shape wrapper and sanitize the label."""
        label = re.sub(r"^root(?=\\s*[([{])", "", value, flags=re.IGNORECASE).strip()
        for pattern in _LABEL_SHAPES:
            match = pattern.fullmatch(label)
            if match:
                label = match.group(1).strip()
                break
        return CanvasText.sanitize(label)

    @staticmethod
    def _node_id(label: str, used_ids: set[str]) -> str:
        """Build a deterministic identifier that cannot collide with an earlier label."""
        slug = _SLUG.sub("_", label.casefold()).strip("_") or "item"
        base = f"mindmap_{slug}"
        candidate = base
        suffix = 2
        while candidate in used_ids:
            candidate = f"{base}_{suffix}"
            suffix += 1
        used_ids.add(candidate)
        return candidate
