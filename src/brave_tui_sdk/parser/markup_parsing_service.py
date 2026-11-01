"""Entry-point service for strict markup parsing."""

from __future__ import annotations

from brave_tui_sdk.parser.markup_parser import MarkupParser
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.registry.component_registry import ComponentRegistry


class MarkupParsingService:
    """Entry-point service for strict markup parsing."""

    @staticmethod
    def parse_markup(markup: str, registry: ComponentRegistry) -> list[UINode | str]:
        """Parse markup using a registry and return its validated node tree."""
        if not isinstance(registry, ComponentRegistry):
            raise TypeError("registry must be a ComponentRegistry")
        return MarkupParser(registry).parse(markup)


parse_markup = MarkupParsingService.parse_markup
