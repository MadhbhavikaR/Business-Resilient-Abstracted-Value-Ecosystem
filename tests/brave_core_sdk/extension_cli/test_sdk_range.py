"""Tests for SDK range defaults and compatibility checks."""

from __future__ import annotations

import pytest

from brave_core_sdk.extension_cli.sdk_range import default_sdk_range, sdk_range_problem


@pytest.mark.parametrize(
    ("version", "expected"),
    [("0.1.0", ">=0.1,<0.2"), ("0.4.7", ">=0.4,<0.5"), ("1.4.2", ">=1.4,<2.0")],
)
def test_default_sdk_range_pins_minor_for_zero_major(version: str, expected: str) -> None:
    assert default_sdk_range(version) == expected


def test_matching_range_has_no_problem() -> None:
    assert sdk_range_problem(">=0.1,<0.2", "0.1.0") is None


def test_range_that_excludes_installed_sdk_reports_problem() -> None:
    problem = sdk_range_problem(">=2.0,<3.0", "0.1.0")

    assert problem is not None
    assert "does not satisfy" in problem


def test_invalid_specifier_reports_problem() -> None:
    problem = sdk_range_problem("not-a-range", "0.1.0")

    assert problem is not None
    assert "not a valid version range" in problem
