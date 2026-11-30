"""Immutable run event record."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

PROTOCOL_VERSION = "1"


@dataclass(frozen=True)
class RunEvent:
    """One event in the audit trail of a workflow run.

    Attributes:
        message_id: Unique identifier of this event.
        run_id: Identifier of the run that emitted the event.
        workflow_id: Identifier of the workflow definition.
        event_type: Wire name of the event type.
        timestamp: ISO 8601 time of emission.
        source: Component that emitted the event.
        correlation_id: Identifier that groups all events of one run.
        causation_id: Message identifier of the event that caused this one.
        step_id: Step that the event belongs to, or None for run-level events.
        protocol_version: Version of the event schema.
        payload: Event-specific data. Must be JSON serializable.
    """

    message_id: str
    run_id: str
    workflow_id: str
    event_type: str
    timestamp: str
    source: str
    correlation_id: str
    causation_id: str | None
    step_id: str | None
    payload: dict[str, Any] = field(default_factory=dict)
    protocol_version: str = PROTOCOL_VERSION

    def to_dict(self) -> dict[str, Any]:
        """Return the event as a JSON serializable dictionary."""
        return {
            "messageId": self.message_id,
            "runId": self.run_id,
            "workflowId": self.workflow_id,
            "type": self.event_type,
            "timestamp": self.timestamp,
            "source": self.source,
            "correlationId": self.correlation_id,
            "causationId": self.causation_id,
            "stepId": self.step_id,
            "protocolVersion": self.protocol_version,
            "payload": dict(self.payload),
        }
