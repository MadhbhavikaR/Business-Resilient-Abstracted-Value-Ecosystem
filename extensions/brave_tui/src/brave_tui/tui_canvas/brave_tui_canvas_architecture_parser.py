"""Parser for the supported Mermaid architecture-beta subset."""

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

_HEADER = "architecture-beta"
_GROUP = re.compile(r"^group\s+([A-Za-z_][A-Za-z0-9_]*)(?:\(([A-Za-z0-9_-]+)\))?\[(.+)\]$")
_SERVICE = re.compile(
    r"^service\s+([A-Za-z_][A-Za-z0-9_]*)(?:\(([A-Za-z0-9_-]+)\))?\[(.+)\](?:\s+in\s+([A-Za-z_][A-Za-z0-9_]*))?$"
)
_JUNCTION = re.compile(r"^junction\s+([A-Za-z_][A-Za-z0-9_]*)$")
_EDGE = re.compile(
    r"^([A-Za-z_][A-Za-z0-9_]*)(?::[LRTB])?\s*(-->|-.->|---|--|-.-)\s*(?:[LRTB]:)?([A-Za-z_][A-Za-z0-9_]*)$"
)
_SHAPES = {
    "database": CanvasShape.DATABASE,
    "disk": CanvasShape.DATABASE,
    "cloud": CanvasShape.ROUNDED,
    "server": CanvasShape.RECTANGLE,
    "internet": CanvasShape.STADIUM,
    "queue": CanvasShape.HEXAGON,
}


class CanvasArchitectureParser:
    """Parse groups, services, junctions, and directed architecture links.

    Node and group identities remain stable and are exposed to the existing
    graph renderer and interactive selection model.
    """

    def parse(self, source: str) -> CanvasDiagram:
        """Parse architecture-beta source into the shared graph model."""
        diagram = CanvasDiagram(source=source, direction=CanvasDirection.LR)
        lines = source.splitlines()
        header_index = next(
            (index for index, raw in enumerate(lines) if raw.strip() and not raw.strip().startswith("%%")),
            None,
        )
        if header_index is None or lines[header_index].strip() != _HEADER:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected an architecture-beta header",
                line=header_index + 1 if header_index is not None else None,
                fix="Start the source with 'architecture-beta'.",
            )
        for number, raw in enumerate(lines[header_index + 1 :], start=header_index + 2):
            text = raw.strip()
            if not text or text.startswith("%%"):
                continue
            group = _GROUP.fullmatch(text)
            if group:
                self._add_group(diagram, group, number)
                continue
            service = _SERVICE.fullmatch(text)
            if service:
                self._add_service(diagram, service, number)
                continue
            junction = _JUNCTION.fullmatch(text)
            if junction:
                node_id = junction.group(1)
                self._add_node(diagram, node_id, node_id, CanvasShape.DIAMOND, None, number)
                continue
            edge = _EDGE.fullmatch(text)
            if edge:
                self._add_edge(diagram, edge, number)
                continue
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                "architecture-beta statement is outside the supported group/service/link subset",
                line=number,
                excerpt=text,
                fix=(
                    "Use 'group id(cloud)[Title]', 'service id(server)[Title] in group', "
                    "'junction id', or 'serviceA:R --> L:serviceB'."
                ),
            )
        if not diagram.nodes:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "architecture-beta contains no components",
                fix="Declare at least one service or junction.",
            )
        return diagram

    @staticmethod
    def _add_group(diagram: CanvasDiagram, match: re.Match[str], line: int) -> None:
        group_id, _icon, label = match.groups()
        if group_id in diagram.subgraphs or group_id in diagram.nodes:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"architecture group id {group_id!r} is declared more than once",
                line=line,
                fix="Give each group, service, and junction a unique id.",
            )
        diagram.subgraphs[group_id] = CanvasSubgraph(
            subgraph_id=group_id,
            title=CanvasText.sanitize(label) or group_id,
            line=line,
        )

    def _add_service(self, diagram: CanvasDiagram, match: re.Match[str], line: int) -> None:
        node_id, icon, label, group_id = match.groups()
        if group_id is not None and group_id not in diagram.subgraphs:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"architecture group {group_id!r} must be declared before its service",
                line=line,
                fix=f"Declare 'group {group_id}(cloud)[...]' before service {node_id!r}.",
            )
        shape = _SHAPES.get((icon or "").casefold(), CanvasShape.RECTANGLE)
        self._add_node(diagram, node_id, label, shape, group_id, line)

    @staticmethod
    def _add_node(
        diagram: CanvasDiagram,
        node_id: str,
        label: str,
        shape: CanvasShape,
        group_id: str | None,
        line: int,
    ) -> None:
        if node_id in diagram.nodes or node_id in diagram.subgraphs:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                f"architecture component id {node_id!r} is declared more than once",
                line=line,
                fix="Give each group, service, and junction a unique id.",
            )
        diagram.nodes[node_id] = CanvasNode(
            node_id=node_id,
            label=CanvasText.sanitize(label) or node_id,
            shape=shape,
            subgraph=group_id,
            line=line,
        )
        if group_id is not None:
            diagram.subgraphs[group_id].members.append(node_id)

    @staticmethod
    def _add_edge(diagram: CanvasDiagram, match: re.Match[str], line: int) -> None:
        source, operator, target = match.groups()
        for node_id in (source, target):
            if node_id not in diagram.nodes:
                raise CanvasError(
                    CanvasErrorCategory.PARSE,
                    f"architecture link references undeclared component {node_id!r}",
                    line=line,
                    fix="Declare each service or junction before linking it.",
                )
        diagram.edges.append(
            CanvasEdge(
                index=len(diagram.edges),
                source=source,
                target=target,
                style=CanvasLineStyle.DOTTED if operator in ("-.->", "-.-") else CanvasLineStyle.SOLID,
                arrow=operator in ("-->", "-.->"),
                line=line,
            )
        )
