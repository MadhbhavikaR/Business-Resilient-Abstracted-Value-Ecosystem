"""Layered graph produced by the layering stage and refined by ordering."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CanvasLayeredGraph:
    """Ranks, layers, and edge chains of a diagram.

    Attributes:
        ranks: Layer index for every real node and dummy node.
        layers: Node ids per layer, left to right within the layer.
        chains: Per edge index, the ids from the layout source to the layout
            target. Intermediate ids are dummy nodes.
        reversed_edges: Edge indexes whose layout direction is opposite to
            the source order. These are back edges of a cycle.
        self_loops: Edge indexes that start and end on one node. They are not laid out.
        dummy_ids: Ids of dummy nodes.

    """

    ranks: dict[str, int] = field(default_factory=dict)
    layers: list[list[str]] = field(default_factory=list)
    chains: dict[int, list[str]] = field(default_factory=dict)
    reversed_edges: set[int] = field(default_factory=set)
    self_loops: set[int] = field(default_factory=set)
    dummy_ids: set[str] = field(default_factory=set)
