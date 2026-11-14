"""Tests for status contribution model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution


class TestStatusContribution:
    """Verify status contribution data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        contribution = StatusContribution(
            extension_id="ext.example",
            slot="left",
            text="Ready",
            priority=5,
            context="workspace",
        )

        assert contribution.extension_id == "ext.example"
        assert contribution.slot == "left"
        assert contribution.text == "Ready"
        assert contribution.priority == 5
        assert contribution.context == "workspace"

    def test_uses_default_priority_and_context(self) -> None:
        contribution = StatusContribution(
            extension_id="ext.example",
            slot="right",
            text="Idle",
        )

        assert contribution.priority == 0
        assert contribution.context == "global"

    def test_rejects_attribute_mutation(self) -> None:
        contribution = StatusContribution(
            extension_id="ext.example",
            slot="left",
            text="Ready",
        )

        with pytest.raises(FrozenInstanceError):
            contribution.text = "Changed"  # type: ignore[misc]
