"""View contract and validation for log-viewer component."""

from __future__ import annotations

from collections.abc import Mapping


class LogViewerComponentScreen:
    """Validates log-viewer attributes."""

    _ALLOWED_ATTRIBUTES = frozenset({"id", "highlight", "auto-scroll"})

    def validate_attributes(self, attrs: Mapping[str, str]) -> list[str]:
        """Validate the attributes set on a log-viewer element.

        Checks for unsupported attribute names and checks that ``auto-scroll``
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
            errors.append(f"unsupported log_viewer attributes: {', '.join(unknown)}")
        auto_scroll = attrs.get("auto-scroll", "").strip().lower()
        if auto_scroll and auto_scroll not in {"true", "false"}:
            errors.append("log_viewer attribute 'auto-scroll' must be true or false")
        return errors
