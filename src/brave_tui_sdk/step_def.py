"""Workflow step definition contract for TUI SDK consumers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StepDef:
    """One workflow step declaration."""

    id: str
    capability: str
    owner_extension: str
    payload: dict[str, object] = field(default_factory=dict)
    timeout_seconds: float | None = None
