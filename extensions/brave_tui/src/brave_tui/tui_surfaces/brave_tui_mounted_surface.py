"""Mounted surface tracking model."""

from __future__ import annotations

from dataclasses import dataclass

from brave_tui_sdk.surface_descriptor import SurfaceDescriptor


@dataclass
class MountedSurface:
    """Tracks one mounted surface and its host object."""

    descriptor: SurfaceDescriptor
    workflow_id: str | None
    host: object
