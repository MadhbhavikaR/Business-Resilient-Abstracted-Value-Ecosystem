"""Tests for dashboard CLI contract module."""

from tui_dashboard.tui_dashboard_cli import TuiDashboardCliContract


class TestTuiDashboardCliContract:
    """Verify dashboard CLI command contract."""

    def test_commands_is_tuple(self) -> None:
        assert isinstance(TuiDashboardCliContract.COMMANDS, tuple)

    def test_commands_contains_expected_entry(self) -> None:
        assert TuiDashboardCliContract.COMMANDS == ("tui shell dashboard",)
