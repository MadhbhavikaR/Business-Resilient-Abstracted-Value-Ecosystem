"""Tests for workspace view controller module."""

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_controller import WorkspaceScreenViewController


class TestWorkspaceScreenViewController:
    """Verify workspace screen asset path contracts."""

    def test_asset_paths_use_expected_filenames(self) -> None:
        controller = WorkspaceScreenViewController()

        assert controller.bsml_path().name == "brave_tui_workspace.bsml"
        assert controller.tcss_path().name == "brave_tui_workspace.tcss"

    def test_asset_paths_resolve_under_root_path(self) -> None:
        controller = WorkspaceScreenViewController()
        root = controller.root_path()

        assert controller.bsml_path().parent == root
        assert controller.tcss_path().parent == root
