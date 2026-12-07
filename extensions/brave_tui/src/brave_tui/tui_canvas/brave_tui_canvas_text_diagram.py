"""Semantic model for render-only Mermaid diagram families."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanvasTextDiagram:
    """A structured text diagram without graph-style node geometry.

    Rows contain a semantic role and sanitized display text. The model is
    intentionally render-only until a stable selectable-item model exists.
    """

    diagram_type: str
    rows: tuple[tuple[str, str], ...]
    item_count: int
    source: str
    warnings: tuple[str, ...] = ()
