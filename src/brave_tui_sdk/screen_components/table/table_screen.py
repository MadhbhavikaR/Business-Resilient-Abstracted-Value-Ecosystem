"""DataTable variant that selects a target row/cell on first click."""

from __future__ import annotations

from collections.abc import Mapping


class TableComponentScreen:
    """Validates table root attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "name", "on-row-select", "on-sort", "disabled", "border"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a table root element.

        Checks for unsupported attribute names and checks that ``disabled``
        is ``true`` or ``false`` when it is set.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported table attributes: {', '.join(unknown)}")
        disabled = attrs.get("disabled", "").strip().lower()
        if disabled and disabled not in {"true", "false"}:
            errors.append("table attribute 'disabled' must be true or false")
        return errors
