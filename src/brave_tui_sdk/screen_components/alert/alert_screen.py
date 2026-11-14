"""View contract and validation for alert component."""

from __future__ import annotations

from collections.abc import Mapping


class AlertComponentScreen:
    """Validates alert attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "text", "severity"})
    _ALLOWED_SEVERITY = frozenset({"info", "success", "warning", "warn", "error"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on an alert element.

        Checks for unsupported attribute names and, when a ``severity`` value
        is given, checks that it is one of the allowed severities.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported alert attributes: {', '.join(unknown)}")
        severity = attrs.get("severity", "").strip().lower()
        if severity and severity not in self._ALLOWED_SEVERITY:
            errors.append("alert severity must be info, success, warning/warn, or error")
        return errors
