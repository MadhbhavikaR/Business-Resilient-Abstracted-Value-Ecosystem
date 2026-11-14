"""View contract and validation for sparkline component."""

from __future__ import annotations

from collections.abc import Mapping


class SparklineComponentScreen:
    """Validates sparkline attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "data"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a sparkline element.

        The ``data`` attribute may be a comma-separated list of numbers. It may
        also be wrapped in square brackets.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported sparkline attributes: {', '.join(unknown)}")

        data = attrs.get("data", "").strip()
        if data:
            if data.startswith("[") and data.endswith("]"):
                data = data[1:-1].strip()
            values = [token.strip() for token in data.split(",") if token.strip()]
            if not values:
                errors.append("sparkline attribute 'data' must have at least one numeric value")
            else:
                for token in values:
                    try:
                        float(token)
                    except ValueError:
                        errors.append("sparkline attribute 'data' must contain numeric values")
                        break
        return errors
