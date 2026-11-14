"""Derived names that the extension scaffold templates consume."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScaffoldPlan:
    """Derived names used by every template."""

    name: str
    version: str
    package: str
    class_name: str
    sdk_range: str
    description: str
