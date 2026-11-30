"""Assign layers to nodes and split long edges with dummy nodes."""

from __future__ import annotations

import networkx as nx

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph


class CanvasLayering:
    """Build a layered graph from a diagram.

    Back edges of a cycle run in reverse for layout only. The original
    edge keeps its direction. Ranks use the longest path in the acyclic graph.
    """

    def build(self, diagram: CanvasDiagram) -> CanvasLayeredGraph:
        """Return ranks, layers, and chains for the diagram.

        Args:
            diagram: Parsed diagram.

        Raises:
            CanvasError: The layout graph still has a cycle.

        """
        graph = CanvasLayeredGraph()
        pairs = self._pairs(diagram, graph)
        dag = self._acyclic(diagram, pairs, graph)
        graph.ranks = self._ranks(diagram, dag)
        self._chains(diagram, graph)
        graph.layers = self._initial_layers(diagram, graph)
        return graph

    @staticmethod
    def _pairs(diagram: CanvasDiagram, graph: CanvasLayeredGraph) -> nx.DiGraph:
        """Return the directed graph of source-to-target pairs, without self loops."""
        digraph = nx.DiGraph()
        digraph.add_nodes_from(diagram.nodes)
        for edge in diagram.edges:
            if edge.source == edge.target:
                graph.self_loops.add(edge.index)
                diagram.warnings.append(f"line {edge.line}: self loop on {edge.source!r} is not drawn")
                continue
            digraph.add_edge(edge.source, edge.target)
        return digraph

    @staticmethod
    def _acyclic(diagram: CanvasDiagram, digraph: nx.DiGraph, graph: CanvasLayeredGraph) -> nx.DiGraph:
        """Reverse the back edges of a DFS so that the layout graph has no cycle."""
        back: set[tuple[str, str]] = set()
        on_stack: set[str] = set()
        for source, target, kind in nx.dfs_labeled_edges(digraph):
            if kind == "forward":
                on_stack.add(target)
            elif kind == "reverse":
                on_stack.discard(target)
            elif kind == "nontree" and target in on_stack:
                back.add((source, target))
        dag = nx.DiGraph()
        dag.add_nodes_from(digraph.nodes)
        for source, target in digraph.edges:
            if (source, target) in back:
                dag.add_edge(target, source)
            else:
                dag.add_edge(source, target)
        if not nx.is_directed_acyclic_graph(dag):
            raise CanvasError(
                CanvasErrorCategory.LAYOUT,
                "layout graph still has a cycle after reversing back edges",
                fix="Remove the cycle or split the diagram into two flowcharts.",
            )
        for edge in diagram.edges:
            if edge.index not in graph.self_loops and (edge.source, edge.target) in back:
                graph.reversed_edges.add(edge.index)
        return dag

    @staticmethod
    def _ranks(diagram: CanvasDiagram, dag: nx.DiGraph) -> dict[str, int]:
        """Return the longest-path rank of every node."""
        ranks = {node_id: 0 for node_id in diagram.nodes}
        for node_id in nx.topological_sort(dag):
            for successor in dag.successors(node_id):
                ranks[successor] = max(ranks[successor], ranks[node_id] + 1)
        return ranks

    @staticmethod
    def _chains(diagram: CanvasDiagram, graph: CanvasLayeredGraph) -> None:
        """Split every laid-out edge into one step per rank, adding dummy nodes."""
        for edge in diagram.edges:
            if edge.index in graph.self_loops:
                continue
            if edge.index in graph.reversed_edges:
                head, tail = edge.target, edge.source
            else:
                head, tail = edge.source, edge.target
            chain = [head]
            for rank in range(graph.ranks[head] + 1, graph.ranks[tail]):
                dummy_id = f"~{edge.index}~{rank}"
                graph.ranks[dummy_id] = rank
                graph.dummy_ids.add(dummy_id)
                chain.append(dummy_id)
            chain.append(tail)
            graph.chains[edge.index] = chain

    @staticmethod
    def _initial_layers(diagram: CanvasDiagram, graph: CanvasLayeredGraph) -> list[list[str]]:
        """Group ids by rank in declaration order."""
        if not graph.ranks:
            return []
        layers: list[list[str]] = [[] for _ in range(max(graph.ranks.values()) + 1)]
        for node_id in diagram.nodes:
            layers[graph.ranks[node_id]].append(node_id)
        for edge in diagram.edges:
            for dummy_id in graph.chains.get(edge.index, [])[1:-1]:
                layers[graph.ranks[dummy_id]].append(dummy_id)
        return layers
