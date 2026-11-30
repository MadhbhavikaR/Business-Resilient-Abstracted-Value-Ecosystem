"""Tests for surface descriptor and lifecycle manager."""

from brave_tui_sdk.surface_descriptor import (
    LIFETIME_PERSISTENT,
    LIFETIME_STEP,
    SurfaceDescriptor,
)
from brave_tui.tui_surfaces.brave_tui_surfaces import SurfaceManager


def test_surface_mount_unmount_and_focus_order():
    manager = SurfaceManager()
    manager.mount(
        SurfaceDescriptor(
            id="b",
            owner_extension="x",
            title="B",
            kind="panel",
            lifetime=LIFETIME_STEP,
        ),
        host=object(),
        workflow_id="wf-1",
    )
    manager.mount(
        SurfaceDescriptor(
            id="a",
            owner_extension="x",
            title="A",
            kind="panel",
            lifetime=LIFETIME_PERSISTENT,
        ),
        host=object(),
        workflow_id="wf-1",
    )
    assert manager.focus_order() == ["a", "b"]
    manager.unmount("b")
    assert manager.mounted_ids() == {"a"}


def test_surface_release_for_workflow_keeps_persistent():
    manager = SurfaceManager()
    manager.mount(
        SurfaceDescriptor(
            id="step-one",
            owner_extension="x",
            title="Step",
            kind="panel",
            lifetime=LIFETIME_STEP,
        ),
        host=object(),
        workflow_id="wf-1",
    )
    manager.mount(
        SurfaceDescriptor(
            id="persist",
            owner_extension="x",
            title="Persist",
            kind="panel",
            lifetime=LIFETIME_PERSISTENT,
        ),
        host=object(),
        workflow_id="wf-1",
    )
    manager.release_for_workflow("wf-1")
    assert manager.mounted_ids() == {"persist"}
