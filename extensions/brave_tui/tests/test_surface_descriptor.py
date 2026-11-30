"""Tests for surface descriptor module."""

from brave_tui_sdk.surface_descriptor import (
    LIFETIME_MODAL,
    LIFETIME_OVERLAY,
    LIFETIME_PERSISTENT,
    LIFETIME_STEP,
    LIFETIME_WORKFLOW,
    SurfaceDescriptor,
)


class TestSurfaceDescriptor:
    """Verify lifetime constants and dataclass defaults."""

    def test_lifetime_constants_are_stable(self) -> None:
        assert LIFETIME_STEP == "STEP"
        assert LIFETIME_WORKFLOW == "WORKFLOW"
        assert LIFETIME_PERSISTENT == "PERSISTENT"
        assert LIFETIME_OVERLAY == "OVERLAY"
        assert LIFETIME_MODAL == "MODAL"

    def test_descriptor_defaults_apply_when_not_overridden(self) -> None:
        descriptor = SurfaceDescriptor(
            id="surface-a",
            owner_extension="demo",
            title="Demo",
            kind="panel",
            lifetime=LIFETIME_STEP,
        )

        assert descriptor.min_width == 40
        assert descriptor.min_height == 8
        assert descriptor.focusable is True
