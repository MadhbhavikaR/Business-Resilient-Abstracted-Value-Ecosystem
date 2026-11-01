"""Capability result payload model."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CapabilityResult:
    """Correlated result for a capability request."""

    execution_id: str
    status: str
    output: dict[str, object] = field(default_factory=dict)
    error: dict[str, object] = field(default_factory=dict)
