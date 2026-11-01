"""Immutable metadata for one registered component."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from textual.widget import Widget

from brave_tui_sdk.parser.ui_node import UINode

ComponentFactory = Callable[[UINode, object], Widget]


@dataclass(frozen=True, slots=True)
class ComponentSpec:
    """Describe a markup tag and the factory that creates its Textual widget."""

    tag: str
    factory: ComponentFactory
    void: bool = False
    container: bool = False
    allowed_attributes: frozenset[str] = frozenset()
