"""Typed event envelope used by the TUI in-process runtime bus."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass(frozen=True)
class EventEnvelope:
    """Standardized envelope for runtime events and workflow correlation."""

    event_id: str
    event_type: str
    timestamp: datetime
    workflow_id: str | None
    step_id: str | None
    execution_id: str | None
    source_extension: str
    payload: dict[str, Any]
    schema_version: int

    @classmethod
    def create(
        cls,
        event_type: str,
        source_extension: str,
        payload: dict[str, Any] | None = None,
        workflow_id: str | None = None,
        step_id: str | None = None,
        execution_id: str | None = None,
        schema_version: int = 1,
    ) -> EventEnvelope:
        """Build a new envelope with runtime-generated id and timestamp."""
        return cls(
            event_id=str(uuid4()),
            event_type=event_type,
            timestamp=datetime.now(timezone.utc),
            workflow_id=workflow_id,
            step_id=step_id,
            execution_id=execution_id,
            source_extension=source_extension,
            payload=dict(payload or {}),
            schema_version=schema_version,
        )
