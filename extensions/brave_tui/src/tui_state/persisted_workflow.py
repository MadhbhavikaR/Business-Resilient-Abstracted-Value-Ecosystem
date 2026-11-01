"""Persisted workflow record model for resumable sessions."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PersistedWorkflow:
    """Serializable snapshot for one interrupted workflow."""

    workflow_id: str
    workflow_type: str
    command: str
    status: str
    created_at: str
    updated_at: str
    expires_at: str
    schema_version: int
    current_step: str | None = None
    context: dict[str, object] = field(default_factory=dict)
    participating_extensions: list[str] = field(default_factory=list)
    artifact_refs: list[str] = field(default_factory=list)
