"""View contract and validation for tree-view component."""

from __future__ import annotations

from collections.abc import Mapping


class TreeViewComponentScreen:
    """Validates tree-view attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "label", "onchange"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a tree-view element.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list with one error message for unsupported attributes, or an
            empty list when all attributes are allowed.

        """
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if not unknown:
            return []
        return [f"unsupported tree_view attributes: {', '.join(unknown)}"]
