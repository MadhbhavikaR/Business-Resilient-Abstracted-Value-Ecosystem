"""Order nodes inside each layer to reduce crossings and keep subgraphs together."""

from __future__ import annotations

from collections.abc import Hashable, Sequence

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_layered_graph import CanvasLayeredGraph


class CanvasOrdering:
    """Reorder the layers of a layered graph in place.

    Barycentre sweeps run down and up. A final pass keeps the members of each
    subgraph in one contiguous block, recursively by nesting level.
    """

    SWEEPS = 4

    def order(self, diagram: CanvasDiagram, graph: CanvasLayeredGraph) -> None:
        """Update ``graph.layers`` with the final left-to-right order.

        Args:
            diagram: Parsed diagram. It provides subgraph membership.
            graph: Layered graph whose layers are reordered.

        """
        if len(graph.layers) < 2:
            self._block_pass(diagram, graph)
            return
        up, down = self._neighbours(graph)
        for sweep in range(self.SWEEPS):
            if sweep % 2 == 0:
                for layer_index in range(1, len(graph.layers)):
                    self._sort_layer(graph, layer_index, up)
            else:
                for layer_index in range(len(graph.layers) - 2, -1, -1):
                    self._sort_layer(graph, layer_index, down)
        self._block_pass(diagram, graph)

    @staticmethod
    def _neighbours(graph: CanvasLayeredGraph) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
        """Return the upper and lower neighbours of every id in the chains."""
        up: dict[str, list[str]] = {}
        down: dict[str, list[str]] = {}
        for chain in graph.chains.values():
            for upper, lower in zip(chain, chain[1:], strict=False):
                up.setdefault(lower, []).append(upper)
                down.setdefault(upper, []).append(lower)
        return up, down

    def _sort_layer(
        self,
        graph: CanvasLayeredGraph,
        layer_index: int,
        neighbours: dict[str, list[str]],
    ) -> None:
        """Sort one layer by the mean position of each id's neighbours."""
        layer = graph.layers[layer_index]
        positions = self._positions(graph)
        keys: dict[str, float] = {}
        for index, node_id in enumerate(layer):
            linked = [positions[n] for n in neighbours.get(node_id, []) if n in positions]
            keys[node_id] = sum(linked) / len(linked) if linked else float(index)
        layer.sort(key=lambda node_id: keys[node_id])

    @staticmethod
    def _positions(graph: CanvasLayeredGraph) -> dict[str, int]:
        """Return the index of every id inside its layer."""
        positions: dict[str, int] = {}
        for layer in graph.layers:
            for index, node_id in enumerate(layer):
                positions[node_id] = index
        return positions

    def _block_pass(self, diagram: CanvasDiagram, graph: CanvasLayeredGraph) -> None:
        """Make subgraph members contiguous in every layer."""
        positions = self._positions(graph)
        chains = {node_id: list(reversed(diagram.node_subgraph_chain(node_id))) for node_id in diagram.nodes}
        for layer in graph.layers:
            layer[:] = self._blocks(layer, positions, chains, 0)

    def _blocks(
        self,
        items: Sequence[str],
        positions: dict[str, int],
        chains: dict[str, list[str]],
        depth: int,
    ) -> list[str]:
        """Return ``items`` regrouped by subgraph at ``depth``, outermost first."""
        groups: dict[Hashable, list[str]] = {}
        for item in items:
            chain = chains.get(item, [])
            key: Hashable = chain[depth] if len(chain) > depth else ("item", item)
            groups.setdefault(key, []).append(item)
        ordered = sorted(
            groups.items(),
            key=lambda pair: sum(positions[m] for m in pair[1]) / len(pair[1]),
        )
        result: list[str] = []
        for key, members in ordered:
            if isinstance(key, str):
                result.extend(self._blocks(members, positions, chains, depth + 1))
            else:
                result.extend(members)
        return result
