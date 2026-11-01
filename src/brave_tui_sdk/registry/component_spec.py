"""Immutable metadata for one registered component."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from textual.widget import Widget

from brave_tui_sdk.parser.ui_node import UINode

ComponentFactory = Callable[[UINode, object], Widget]
AttributeEnumContracts = dict[str, frozenset[str]]
AttributeTypeContracts = dict[str, str]
ComponentValidationSchema = dict[str, object]


@dataclass(frozen=True, slots=True)
class ComponentSpec:
    """Describe a markup tag and the factory that creates its Textual widget."""

    tag: str
    factory: ComponentFactory
    void: bool = False
    container: bool = False
    allowed_attributes: frozenset[str] = frozenset()
    allowed_parents: frozenset[str] = frozenset()
    required_ancestor_tags: frozenset[str] = frozenset()
    attribute_enum_contracts: AttributeEnumContracts = field(default_factory=dict)
    attribute_type_contracts: AttributeTypeContracts = field(default_factory=dict)

    def schema(self) -> ComponentValidationSchema:
        """Expose the full validation schema contract for this component."""
        return {
            "tag": self.tag,
            "void": self.void,
            "container": self.container,
            "allowed_attributes": self.allowed_attributes,
            "allowed_parents": self.allowed_parents,
            "required_ancestor_tags": self.required_ancestor_tags,
            "attribute_enum_contracts": self.attribute_enum_contracts,
            "attribute_type_contracts": self.attribute_type_contracts,
        }
