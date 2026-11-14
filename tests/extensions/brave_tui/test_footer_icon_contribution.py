"""Tests for footer icon contribution model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution


class TestFooterIconContribution:
    """Verify footer icon contribution data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        contribution = FooterIconContribution(
            extension_id="ext.example",
            icon_id="sync",
            icon="SYNC",
            value="3",
            tooltip="Sync events",
            active=False,
            priority=7,
            context="workspace",
        )

        assert contribution.extension_id == "ext.example"
        assert contribution.icon_id == "sync"
        assert contribution.icon == "SYNC"
        assert contribution.value == "3"
        assert contribution.tooltip == "Sync events"
        assert contribution.active is False
        assert contribution.priority == 7
        assert contribution.context == "workspace"

    def test_uses_default_values(self) -> None:
        contribution = FooterIconContribution(
            extension_id="ext.example",
            icon_id="sync",
            icon="SYNC",
            value="0",
            tooltip="Idle",
        )

        assert contribution.active is True
        assert contribution.priority == 0
        assert contribution.context == "global"

    def test_rejects_attribute_mutation(self) -> None:
        contribution = FooterIconContribution(
            extension_id="ext.example",
            icon_id="sync",
            icon="SYNC",
            value="0",
            tooltip="Idle",
        )

        with pytest.raises(FrozenInstanceError):
            contribution.value = "1"  # type: ignore[misc]
