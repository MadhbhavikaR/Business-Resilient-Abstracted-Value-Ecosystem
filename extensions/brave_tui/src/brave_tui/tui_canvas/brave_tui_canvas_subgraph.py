"""Named subgraph of a parsed canvas diagram."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CanvasSubgraph:
    """A named group of nodes. Subgraphs may nest.

    Attributes:
        subgraph_id: Identifier from the ``subgraph`` line.
        title: Text drawn on the subgraph border.
        parent: Id of the enclosing subgraph, or None at the top level.
        members: Ids of nodes declared directly inside this subgraph.
        line: One-based source line of the ``subgraph`` statement.

    """

    subgraph_id: str
    title: str
    parent: str | None = None
    members: list[str] = field(default_factory=list)
    line: int | None = None
