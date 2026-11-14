"""Tests for workspace model module."""

from dataclasses import FrozenInstanceError

import pytest

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_model import WorkspaceScreenModel


class TestWorkspaceScreenModel:
    """Verify workspace model data contract behavior."""

    def test_preserves_constructor_values(self) -> None:
        model = WorkspaceScreenModel(
            session_status="active",
            workspace="/tmp/workspace",
        )

        assert model.session_status == "active"
        assert model.workspace == "/tmp/workspace"

    def test_rejects_attribute_mutation(self) -> None:
        model = WorkspaceScreenModel(
            session_status="active",
            workspace="/tmp/workspace",
        )

        with pytest.raises(FrozenInstanceError):
            model.workspace = "/tmp/other"  # type: ignore[misc]
