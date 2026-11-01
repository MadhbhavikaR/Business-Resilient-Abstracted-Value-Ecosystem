"""Tests for TUI dashboard model module."""

from dataclasses import FrozenInstanceError

import pytest

from tui_dashboard.tui_dashboard_model import TuiDashboardModel


class TestTuiDashboardModel:
    """Verify dashboard model data contract behavior."""

    def test_preserves_constructor_values(self) -> None:
        model = TuiDashboardModel(
            session_status="active",
            workspace="/tmp/workspace",
        )

        assert model.session_status == "active"
        assert model.workspace == "/tmp/workspace"

    def test_rejects_attribute_mutation(self) -> None:
        model = TuiDashboardModel(
            session_status="active",
            workspace="/tmp/workspace",
        )

        with pytest.raises(FrozenInstanceError):
            model.workspace = "/tmp/other"  # type: ignore[misc]
