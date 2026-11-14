"""View contract and validation for notification-toast component."""

from __future__ import annotations

from collections.abc import Mapping


class NotificationToastComponentScreen:
    """Validates toast attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "text", "severity"})
    _ALLOWED_SEVERITY = frozenset({"info", "success", "warning", "warn", "error"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a notification-toast element.

        Checks for unsupported attribute names and checks that ``severity``
        is one of the allowed severities when it is set.

        Args:
            attrs: Mapping of attribute names to their string values.

        Returns:
            A list of error messages. The list is empty when all attributes
            are valid.

        """
        errors: list[str] = []
        unknown = sorted(set(attrs) - self._ALLOWED_ATTRIBUTES)
        if unknown:
            errors.append(f"unsupported notification_toast attributes: {', '.join(unknown)}")
        severity = attrs.get("severity", "").strip().lower()
        if severity and severity not in self._ALLOWED_SEVERITY:
            errors.append("notification_toast severity must be info, success, warning/warn, or error")
        return errors
