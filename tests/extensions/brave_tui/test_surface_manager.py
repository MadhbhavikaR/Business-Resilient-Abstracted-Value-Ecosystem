"""Tests for surface manager lifecycle module."""

import pytest

from brave_tui_sdk.surface_descriptor import (
    LIFETIME_MODAL,
    LIFETIME_PERSISTENT,
    LIFETIME_STEP,
    SurfaceDescriptor,
)
from brave_tui.tui_surfaces.brave_tui_surface_manager import SurfaceManager


class TestSurfaceManager:
    """Verify deterministic surface lifecycle behavior."""

    def test_mount_rejects_duplicate_surface_id(self) -> None:
        manager = SurfaceManager()
        descriptor = SurfaceDescriptor(
            id="surface-a",
            owner_extension="demo",
            title="Demo",
            kind="panel",
            lifetime=LIFETIME_STEP,
        )

        manager.mount(descriptor=descriptor, host=object(), workflow_id="wf-1")

        with pytest.raises(ValueError, match="surface already mounted"):
            manager.mount(descriptor=descriptor, host=object(), workflow_id="wf-1")

    def test_release_for_workflow_keeps_persistent_and_other_workflows(self) -> None:
        manager = SurfaceManager()
        manager.mount(
            descriptor=SurfaceDescriptor(
                id="step-surface",
                owner_extension="demo",
                title="Step",
                kind="panel",
                lifetime=LIFETIME_STEP,
            ),
            host=object(),
            workflow_id="wf-1",
        )
        manager.mount(
            descriptor=SurfaceDescriptor(
                id="modal-surface",
                owner_extension="demo",
                title="Modal",
                kind="panel",
                lifetime=LIFETIME_MODAL,
            ),
            host=object(),
            workflow_id="wf-1",
        )
        manager.mount(
            descriptor=SurfaceDescriptor(
                id="persistent-surface",
                owner_extension="demo",
                title="Persistent",
                kind="panel",
                lifetime=LIFETIME_PERSISTENT,
            ),
            host=object(),
            workflow_id="wf-1",
        )
        manager.mount(
            descriptor=SurfaceDescriptor(
                id="other-workflow-surface",
                owner_extension="demo",
                title="Other",
                kind="panel",
                lifetime=LIFETIME_STEP,
            ),
            host=object(),
            workflow_id="wf-2",
        )

        manager.release_for_workflow("wf-1")

        assert manager.mounted_ids() == {"persistent-surface", "other-workflow-surface"}

    def test_validate_size_uses_descriptor_minimum_bounds(self) -> None:
        manager = SurfaceManager()
        descriptor = SurfaceDescriptor(
            id="surface-size",
            owner_extension="demo",
            title="Size",
            kind="panel",
            lifetime=LIFETIME_STEP,
            min_width=80,
            min_height=20,
        )

        assert manager.validate_size(descriptor, width=80, height=20) is True
        assert manager.validate_size(descriptor, width=79, height=20) is False
        assert manager.validate_size(descriptor, width=80, height=19) is False
