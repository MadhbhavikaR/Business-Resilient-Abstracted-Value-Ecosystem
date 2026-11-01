"""Workflow runtime state model."""

from __future__ import annotations

from dataclasses import dataclass, field

STATE_IDLE = "IDLE"
STATE_INPUT = "INPUT"
STATE_WAITING = "WAITING"
STATE_RUNNING = "RUNNING"
STATE_RETRYING = "RETRYING"
STATE_COMPLETED = "COMPLETED"
STATE_FAILED = "FAILED"
STATE_CANCELLED = "CANCELLED"
STATE_SKIPPED = "SKIPPED"
STATE_INTERRUPTED = "INTERRUPTED"
STATE_PERSISTED = "PERSISTED"
STATE_EXPIRED = "EXPIRED"

CANONICAL_STATES: set[str] = {
    STATE_IDLE,
    STATE_INPUT,
    STATE_WAITING,
    STATE_RUNNING,
    STATE_RETRYING,
    STATE_COMPLETED,
    STATE_FAILED,
    STATE_CANCELLED,
    STATE_SKIPPED,
    STATE_INTERRUPTED,
    STATE_PERSISTED,
    STATE_EXPIRED,
}


@dataclass
class Workflow:
    """Execution state tracked for one running workflow."""

    workflow_id: str
    workflow_type: str
    command: str
    status: str = STATE_IDLE
    current_step: str | None = None
    context: dict[str, object] = field(default_factory=dict)
    participating_extensions: list[str] = field(default_factory=list)
