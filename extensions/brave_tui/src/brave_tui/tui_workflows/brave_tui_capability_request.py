"""Capability request payload model."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CapabilityRequest:
    """Request emitted by workflow runtime for capability execution."""

    capability: str
    workflow_id: str
    step_id: str
    execution_id: str
    input: dict[str, object] = field(default_factory=dict)
