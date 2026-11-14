"""Surface manager for workflow-owned TUI lifecycle."""

from __future__ import annotations

from brave_tui.tui_surfaces.brave_tui_mounted_surface import MountedSurface
from brave_tui_sdk.surface_descriptor import (
    LIFETIME_MODAL,
    LIFETIME_OVERLAY,
    LIFETIME_STEP,
    LIFETIME_WORKFLOW,
    SurfaceDescriptor,
)


class SurfaceManager:
    """Allocates, mounts, and unmounts extension-owned surfaces."""

    def __init__(self) -> None:
        self._mounted: dict[str, MountedSurface] = {}

    def mount(
        self,
        descriptor: SurfaceDescriptor,
        host: object,
        workflow_id: str | None = None,
    ) -> None:
        if descriptor.id in self._mounted:
            raise ValueError(f"surface already mounted: {descriptor.id}")
        self._mounted[descriptor.id] = MountedSurface(descriptor, workflow_id, host)

    def unmount(self, surface_id: str) -> None:
        self._mounted.pop(surface_id, None)

    def list_mounted(self) -> list[MountedSurface]:
        return list(self._mounted.values())

    def mounted_ids(self) -> set[str]:
        return set(self._mounted)

    def clear_all(self) -> None:
        self._mounted.clear()

    def release_for_workflow(self, workflow_id: str) -> None:
        removable = []
        for mounted in self._mounted.values():
            if mounted.workflow_id != workflow_id:
                continue
            if mounted.descriptor.lifetime in {
                LIFETIME_STEP,
                LIFETIME_WORKFLOW,
                LIFETIME_MODAL,
                LIFETIME_OVERLAY,
            }:
                removable.append(mounted.descriptor.id)
        for surface_id in removable:
            self.unmount(surface_id)

    def focus_order(self) -> list[str]:
        focusable = [item for item in self._mounted.values() if item.descriptor.focusable]
        focusable.sort(key=lambda item: item.descriptor.id)
        return [item.descriptor.id for item in focusable]

    def validate_size(self, descriptor: SurfaceDescriptor, width: int, height: int) -> bool:
        return width >= descriptor.min_width and height >= descriptor.min_height
