"""View contract and validation for dropdown component."""

from __future__ import annotations

from collections.abc import Mapping


class DropdownComponentScreen:
    """Validates dropdown attributes."""

    _ALLOWED_ATTRIBUTES = frozenset(
        {"id", "prompt", "allow-blank", "value", "disabled", "name", "required", "readonly"}
    )

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a dropdown element.

        Checks for unsupported attribute names and checks that the boolean
        attributes ``allow-blank``, ``disabled``, ``required``, and ``readonly``
        hold ``true`` or ``false`` when they are set.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported dropdown attributes: {', '.join(unknown)}")
        for attr in ("allow-blank", "disabled", "required", "readonly"):
            value = attrs.get(attr, "").strip().lower()
            if value and value not in {"true", "false"}:
                errors.append(f"dropdown attribute '{attr}' must be true or false")
        return errors
