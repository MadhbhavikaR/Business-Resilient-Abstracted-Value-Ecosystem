"""Tests for mounted surface model module."""

from brave_tui.tui_surfaces.brave_tui_mounted_surface import MountedSurface
from brave_tui_sdk.surface_descriptor import LIFETIME_STEP, SurfaceDescriptor


class TestMountedSurface:
    """Verify mounted surface data contract."""

    def test_preserves_descriptor_workflow_and_host(self) -> None:
        descriptor = SurfaceDescriptor(
            id="surface-1",
            owner_extension="demo",
            title="Demo",
            kind="panel",
            lifetime=LIFETIME_STEP,
        )
        host = object()

        mounted = MountedSurface(descriptor=descriptor, workflow_id="wf-1", host=host)

        assert mounted.descriptor is descriptor
        assert mounted.workflow_id == "wf-1"
        assert mounted.host is host

    def test_allows_none_workflow_id(self) -> None:
        descriptor = SurfaceDescriptor(
            id="surface-2",
            owner_extension="demo",
            title="Demo 2",
            kind="panel",
            lifetime=LIFETIME_STEP,
        )

        mounted = MountedSurface(descriptor=descriptor, workflow_id=None, host=object())

        assert mounted.workflow_id is None
