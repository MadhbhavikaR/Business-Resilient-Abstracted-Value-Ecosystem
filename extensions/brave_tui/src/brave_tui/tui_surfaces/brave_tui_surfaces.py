"""Surface manager for workflow-owned TUI view lifecycle."""

from __future__ import annotations

from brave_tui.tui_surfaces.brave_tui_mounted_surface import MountedSurface
from brave_tui_sdk.surface_descriptor import (
    LIFETIME_MODAL,
    LIFETIME_OVERLAY,
    LIFETIME_PERSISTENT,
    LIFETIME_STEP,
    LIFETIME_WORKFLOW,
    SurfaceDescriptor,
)
from brave_tui.tui_surfaces.brave_tui_surface_manager import SurfaceManager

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
