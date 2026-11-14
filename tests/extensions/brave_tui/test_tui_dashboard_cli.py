"""Tests for workspace CLI contract module."""

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_cli import WorkspaceScreenCliContract


class TestWorkspaceScreenCliContract:
    """Verify workspace CLI command contract."""

    def test_commands_is_tuple(self) -> None:
        assert isinstance(WorkspaceScreenCliContract.COMMANDS, tuple)

    def test_commands_contains_expected_entry(self) -> None:
        assert WorkspaceScreenCliContract.COMMANDS == ("tui shell workspace",)
