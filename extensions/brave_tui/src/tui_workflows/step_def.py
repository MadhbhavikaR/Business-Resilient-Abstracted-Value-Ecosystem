"""Workflow step definition model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StepDef:
    """Declares one flat workflow step mapped to a capability."""

    id: str
    capability: str
    owner_extension: str
