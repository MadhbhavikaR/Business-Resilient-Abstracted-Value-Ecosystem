"""Tests for dashboard view controller module."""

from tui_dashboard.tui_dashboard_controller import TuiDashboardViewController


class TestTuiDashboardViewController:
    """Verify dashboard screen asset path contracts."""

    def test_asset_paths_use_expected_filenames(self) -> None:
        controller = TuiDashboardViewController()

        assert controller.bsml_path().name == "tui_dashboard.bsml"
        assert controller.tcss_path().name == "tui_dashboard.tcss"

    def test_asset_paths_resolve_under_root_path(self) -> None:
        controller = TuiDashboardViewController()
        root = controller.root_path()

        assert controller.bsml_path().parent == root
        assert controller.tcss_path().parent == root
