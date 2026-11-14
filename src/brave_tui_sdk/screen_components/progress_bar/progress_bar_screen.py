"""View contract and validation for progress-bar component."""

from __future__ import annotations

from collections.abc import Mapping


class ProgressBarComponentScreen:
    """Validates progress attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "total", "value", "show-percentage", "show-eta"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a progress-bar element.

        Checks for unsupported attribute names, checks that ``total`` and
        ``value`` parse as numbers when set, and checks that ``show-percentage``
        and ``show-eta`` are ``true`` or ``false`` when set.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported progress_bar attributes: {', '.join(unknown)}")
        for attr in ("total", "value"):
            value = attrs.get(attr, "").strip()
            if not value:
                continue
            try:
                float(value)
            except ValueError:
                errors.append(f"progress_bar attribute '{attr}' must be numeric")
        for attr in ("show-percentage", "show-eta"):
            value = attrs.get(attr, "").strip().lower()
            if value and value not in {"true", "false"}:
                errors.append(f"progress_bar attribute '{attr}' must be true or false")
        return errors
