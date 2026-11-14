"""View contract and validation for accordion component."""

from __future__ import annotations

from collections.abc import Mapping


class AccordionComponentScreen:
    """Validates accordion root attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on an accordion root element.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list with one error message for unsupported attributes, or an
            empty list when all attributes are allowed.

        """
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if not unknown:
            return []
        return [f"unsupported accordion attributes: {', '.join(unknown)}"]
