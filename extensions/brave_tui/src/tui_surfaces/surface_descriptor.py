"""Surface descriptor for workflow-owned UI allocations."""

from __future__ import annotations

from dataclasses import dataclass

LIFETIME_STEP = "STEP"
LIFETIME_WORKFLOW = "WORKFLOW"
LIFETIME_PERSISTENT = "PERSISTENT"
LIFETIME_OVERLAY = "OVERLAY"
LIFETIME_MODAL = "MODAL"


@dataclass(frozen=True)
class SurfaceDescriptor:
    """Describes one mountable surface slot in the workspace."""

    id: str
    owner_extension: str
    title: str
    kind: str
    lifetime: str
    min_width: int = 40
    min_height: int = 8
    focusable: bool = True
