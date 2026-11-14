"""SDK namespace for workspace surface lifecycle."""

from __future__ import annotations

from brave_tui_sdk.surface_descriptor import SurfaceDescriptor


class TuiSdkSurfaces:
    """Methods for mounting and unmounting workspace surfaces."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

    def mount(
        self,
        descriptor: SurfaceDescriptor,
        host: object,
        workflow_id: str | None = None,
    ) -> None:
        """Mount a new UI surface under runtime ownership.

        Args:
            descriptor: Surface metadata (id, title, slot, lifetime).
            host: Widget/controller object rendered for the surface.
            workflow_id: Optional workflow scope for lifecycle cleanup.

        """
        self._runtime.surfaces.mount(descriptor, host, workflow_id=workflow_id)

    def unmount(self, surface_id: str) -> None:
        """Unmount one previously mounted surface by id."""
        self._runtime.surfaces.unmount(surface_id)

    def list_mounted_ids(self) -> set[str]:
        """Return ids of surfaces currently mounted in the runtime."""
        return self._runtime.surfaces.mounted_ids()
