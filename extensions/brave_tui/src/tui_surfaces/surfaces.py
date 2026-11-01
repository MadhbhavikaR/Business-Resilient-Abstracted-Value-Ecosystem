"""Surface manager for workflow-owned TUI view lifecycle."""

from __future__ import annotations

from tui_surfaces.mounted_surface import MountedSurface
from tui_surfaces.surface_descriptor import (
    LIFETIME_MODAL,
    LIFETIME_OVERLAY,
    LIFETIME_PERSISTENT,
    LIFETIME_STEP,
    LIFETIME_WORKFLOW,
    SurfaceDescriptor,
)
from tui_surfaces.surface_manager import SurfaceManager

__all__ = [
    "MountedSurface",
    "SurfaceManager",
    "SurfaceDescriptor",
    "LIFETIME_STEP",
    "LIFETIME_WORKFLOW",
    "LIFETIME_PERSISTENT",
    "LIFETIME_OVERLAY",
    "LIFETIME_MODAL",
]
