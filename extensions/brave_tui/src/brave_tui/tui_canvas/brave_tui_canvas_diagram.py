"""Parsed flowchart: nodes, edges, subgraphs, and styles."""

from __future__ import annotations

from dataclasses import dataclass, field

from brave_tui.tui_canvas.brave_tui_canvas_direction import CanvasDirection
from brave_tui.tui_canvas.brave_tui_canvas_edge import CanvasEdge
from brave_tui.tui_canvas.brave_tui_canvas_node import CanvasNode
from brave_tui.tui_canvas.brave_tui_canvas_subgraph import CanvasSubgraph


@dataclass
class CanvasDiagram:
    """Model of one parsed Mermaid flowchart.

    The model holds no Textual, Rich, or terminal state.

    Attributes:
        direction: Flow direction from the header.
        nodes: Nodes keyed by id, in first-declaration order.
        edges: Edges in source order.
        subgraphs: Subgraphs keyed by id, in declaration order.
        class_defs: Named style properties from ``classDef`` statements.
        warnings: Non-fatal notices, such as ignored statements.
        source: Original Mermaid text.

    """

    direction: CanvasDirection = CanvasDirection.TB
    nodes: dict[str, CanvasNode] = field(default_factory=dict)
    edges: list[CanvasEdge] = field(default_factory=list)
    subgraphs: dict[str, CanvasSubgraph] = field(default_factory=dict)
    class_defs: dict[str, dict[str, str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    source: str = ""

    def subgraph_nodes(self, subgraph_id: str) -> list[str]:
        """Return the ids of every node inside a subgraph, including nested ones."""
        found: list[str] = []
        for node in self.nodes.values():
            if node.subgraph is not None and self.is_within(node.subgraph, subgraph_id):
                found.append(node.node_id)
        return found

    def is_within(self, subgraph_id: str | None, ancestor_id: str) -> bool:
        """Return True when ``subgraph_id`` is ``ancestor_id`` or sits under it."""
        current = subgraph_id
        while current is not None:
            if current == ancestor_id:
                return True
            current = self.subgraphs[current].parent
        return False

    def subgraph_height(self, subgraph_id: str) -> int:
        """Return the number of nested levels under a subgraph, counting itself."""
        children = [s.subgraph_id for s in self.subgraphs.values() if s.parent == subgraph_id]
        if not children:
            return 1
        return 1 + max(self.subgraph_height(child) for child in children)

    def node_subgraph_chain(self, node_id: str) -> list[str]:
        """Return the subgraph ids that contain a node, innermost first."""
        chain: list[str] = []
        current = self.nodes[node_id].subgraph
        while current is not None:
            chain.append(current)
            current = self.subgraphs[current].parent
        return chain
