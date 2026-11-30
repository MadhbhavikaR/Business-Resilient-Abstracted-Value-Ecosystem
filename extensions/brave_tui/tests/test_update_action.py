"""Tests for update action model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_runtime_pkg.brave_tui_update_action import UpdateAction


class TestUpdateAction:
    """Verify update action data model behavior."""

    def test_preserves_constructor_values(self) -> None:
        action = UpdateAction(text="Install update", action_command="/updates:install cli")

        assert action.text == "Install update"
        assert action.action_command == "/updates:install cli"

    def test_rejects_attribute_mutation(self) -> None:
        action = UpdateAction(text="Install update", action_command="/updates:install cli")

        with pytest.raises(FrozenInstanceError):
            action.text = "Changed"  # type: ignore[misc]
