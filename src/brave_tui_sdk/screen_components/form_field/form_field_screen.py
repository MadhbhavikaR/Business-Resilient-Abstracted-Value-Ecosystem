"""View contract and validation for form-field component."""

from __future__ import annotations

from collections.abc import Mapping


class FormFieldComponentScreen:
    """Validates form-field root attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "name", "onsubmit", "onreset", "oninvalid"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a form-field root element.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list with one error message for unsupported attributes, or an
            empty list when all attributes are allowed.

        """
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if not unknown:
            return []
        return [f"unsupported form_field attributes: {', '.join(unknown)}"]
