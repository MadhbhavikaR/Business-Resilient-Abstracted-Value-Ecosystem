"""Unit tests for the BSML control constraint validator."""

from __future__ import annotations

import pytest

from brave_tui_sdk.app.control_constraint_validator import ControlConstraintValidator
from brave_tui_sdk.parser.ui_node import UINode


def _node(tag: str, **attrs: str) -> UINode:
    return UINode(tag=tag, attrs=dict(attrs))


@pytest.mark.parametrize(
    ("node", "value", "expected"),
    [
        (_node("input", minlength="3"), "ab", "must be at least 3 characters"),
        (_node("input", maxlength="3"), "abcd", "must be at most 3 characters"),
        (_node("input", minlength="x"), "ab", "invalid minlength value on control"),
        (_node("input", maxlength="x"), "ab", "invalid maxlength value on control"),
        (_node("input", minlength="2"), "abc", None),
        (_node("date-picker", min="2024-01-10"), "2024-01-09", "must be on or after 2024-01-10"),
        (_node("date-picker", max="2024-01-10"), "2024-01-11", "must be on or before 2024-01-10"),
        (_node("date-picker"), "10/01/2024", "invalid date format, expected YYYY-MM-DD"),
        (_node("calendar-picker", month="02"), "2024-03-01", "must be in month 02"),
        (_node("time-picker", min="09:00"), "08:30", "must be at or after 09:00"),
        (_node("time-picker", max="17:00"), "18:00", "must be at or before 17:00"),
        (_node("time-picker"), "25:00", "invalid time format, expected HH:MM or HH:MM:SS"),
        (_node("time-picker", max="17:00"), "16:45", None),
        (_node("button"), "anything", None),
        (_node("input", maxlength="3"), "", None),
        (_node("input", pattern=r"\d{3}"), "123", None),
        (_node("input", pattern=r"\d{3}"), "1234", r"must match pattern \d{3}"),
        (_node("input", pattern=r"\d{3}"), "12a", r"must match pattern \d{3}"),
        (_node("input", pattern="[unclosed"), "abc", "invalid pattern on control"),
        (_node("input", pattern=r"\d{3}"), "", None),
    ],
)
def test_validate_constraints_reports_expected_message(
    node: UINode,
    value: str,
    expected: str | None,
) -> None:
    assert ControlConstraintValidator.validate_constraints(node, value) == expected


def test_validate_required_respects_required_attribute() -> None:
    optional = _node("input")
    required = _node("input", required="")

    assert ControlConstraintValidator.validate_required(optional, None) is True
    assert ControlConstraintValidator.validate_required(required, None) is False
    assert ControlConstraintValidator.validate_required(required, "  ") is False
    assert ControlConstraintValidator.validate_required(required, "x") is True


def test_validate_required_uses_truthiness_for_checkbox_and_radio() -> None:
    checkbox = _node("checkbox", required="true")
    radio = _node("input", type="radio", required="true")

    assert ControlConstraintValidator.validate_required(checkbox, False) is False
    assert ControlConstraintValidator.validate_required(checkbox, True) is True
    assert ControlConstraintValidator.validate_required(radio, None) is False
    assert ControlConstraintValidator.validate_required(radio, "yes") is True
