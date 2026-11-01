"""Workflow step definition contract for TUI SDK consumers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StepDef:
    """One workflow step declaration."""

    id: str
    capability: str
    payload: dict[str, object]
    timeout_seconds: float | None = None
