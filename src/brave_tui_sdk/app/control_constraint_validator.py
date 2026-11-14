"""Validation rules for BSML form controls."""

from __future__ import annotations

from datetime import date, time
import re

from brave_tui_sdk.app.builtin_component_helpers import BuiltinComponentHelpers
from brave_tui_sdk.parser.ui_node import UINode


class ControlConstraintValidator:
    """Checks required, length, date, and time constraints on a BSML control."""

    @staticmethod
    def validate_required(node: UINode, value: object | None) -> bool:
        """Check that a required control has a value.

        Checkboxes, switches, and radio inputs count as filled when ``value``
        is truthy. Other controls count as filled when ``value`` is not
        ``None`` and its string form is not blank.

        Args:
            node: The BSML control node.
            value: The current control value.

        Returns:
            ``True`` if the control is not required or has a value, otherwise ``False``.

        """
        if not BuiltinComponentHelpers.bool_attr(node.attrs.get("required")):
            return True
        if node.tag in {"checkbox", "switch"}:
            return bool(value)
        if node.tag == "input" and node.attrs.get("type", "text").strip().lower() == "radio":
            return bool(value)
        if value is None:
            return False
        return str(value).strip() != ""

    @classmethod
    def validate_constraints(cls, node: UINode, value: object | None) -> str | None:
        """Check the length, pattern, date, or time constraints of a control.

        Args:
            node: The BSML control node.
            value: The current control value. Empty values are not checked.

        Returns:
            A message that describes the first failed constraint, or ``None``
            if all constraints pass or the tag has no constraints.

        """
        if value in (None, ""):
            return None
        text_value = str(value).strip()
        if node.tag == "input":
            return cls._check_text_length(node, text_value) or cls._check_pattern(node, text_value)
        if node.tag in {"date-picker", "calendar-picker"}:
            return cls._check_date(node, text_value)
        if node.tag == "time-picker":
            return cls._check_time(node, text_value)
        return None

    @staticmethod
    def _check_text_length(node: UINode, text_value: str) -> str | None:
        min_length = node.attrs.get("minlength", "").strip()
        if min_length:
            try:
                min_value = int(min_length)
            except ValueError:
                return "invalid minlength value on control"
            if len(text_value) < min_value:
                return f"must be at least {min_value} characters"
        max_length = node.attrs.get("maxlength", "").strip()
        if max_length:
            try:
                max_value = int(max_length)
            except ValueError:
                return "invalid maxlength value on control"
            if len(text_value) > max_value:
                return f"must be at most {max_value} characters"
        return None

    @staticmethod
    def _check_pattern(node: UINode, text_value: str) -> str | None:
        pattern = node.attrs.get("pattern", "")
        if not pattern:
            return None
        try:
            matched = re.fullmatch(pattern, text_value) is not None
        except re.error:
            return "invalid pattern on control"
        if not matched:
            return f"must match pattern {pattern}"
        return None

    @staticmethod
    def _check_date(node: UINode, text_value: str) -> str | None:
        try:
            parsed = date.fromisoformat(text_value)
        except ValueError:
            return "invalid date format, expected YYYY-MM-DD"
        min_value = node.attrs.get("min", "").strip()
        if min_value:
            try:
                if parsed < date.fromisoformat(min_value):
                    return f"must be on or after {min_value}"
            except ValueError:
                return "invalid minimum date format on control"
        max_value = node.attrs.get("max", "").strip()
        if max_value:
            try:
                if parsed > date.fromisoformat(max_value):
                    return f"must be on or before {max_value}"
            except ValueError:
                return "invalid maximum date format on control"
        if node.tag == "calendar-picker":
            month_value = node.attrs.get("month", "").strip()
            if month_value and not parsed.isoformat().startswith(f"{month_value}-"):
                return f"must be in month {month_value}"
        return None

    @staticmethod
    def _check_time(node: UINode, text_value: str) -> str | None:
        try:
            parsed_time = time.fromisoformat(text_value)
        except ValueError:
            return "invalid time format, expected HH:MM or HH:MM:SS"
        min_value = node.attrs.get("min", "").strip()
        if min_value:
            try:
                if parsed_time < time.fromisoformat(min_value):
                    return f"must be at or after {min_value}"
            except ValueError:
                return "invalid minimum time format on control"
        max_value = node.attrs.get("max", "").strip()
        if max_value:
            try:
                if parsed_time > time.fromisoformat(max_value):
                    return f"must be at or before {max_value}"
            except ValueError:
                return "invalid maximum time format on control"
        return None
