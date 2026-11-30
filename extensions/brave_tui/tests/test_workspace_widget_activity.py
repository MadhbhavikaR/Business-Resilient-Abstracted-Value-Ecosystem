"""Regression tests: workspace navigation buttons must not overlay the activity panel."""

import asyncio

from textual.widgets import Static

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
from doubles.extensions.brave_tui.host import _Host


def _run(scenario) -> None:
    async def _wrapped() -> None:
        app = _Host()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await scenario(app.query_one(WorkspaceWidget), pilot)

    asyncio.run(_wrapped())


def test_navigation_row_hidden_while_activity_open_and_restored_after() -> None:
    async def scenario(workspace: WorkspaceWidget, pilot) -> None:
        workspace._set_navigation("previous-cmd", "next-cmd")
        actions = workspace.query_one("#workspace-actions")
        assert actions.display

        workspace.show_activity(Static("panel", id="activity-panel"))
        await pilot.pause()
        assert not actions.display

        workspace.hide_activity()
        await pilot.pause()
        assert actions.display

    _run(scenario)


def test_navigation_update_during_activity_stays_hidden() -> None:
    async def scenario(workspace: WorkspaceWidget, pilot) -> None:
        workspace.show_activity(Static("panel", id="activity-panel"))
        await pilot.pause()
        workspace._set_navigation("previous-cmd", "")
        await pilot.pause()
        assert not workspace.query_one("#workspace-actions").display

        workspace.hide_activity()
        await pilot.pause()
        assert workspace.query_one("#workspace-actions").display

    _run(scenario)


def test_row_stays_hidden_after_activity_closes_without_navigation() -> None:
    async def scenario(workspace: WorkspaceWidget, pilot) -> None:
        workspace.show_activity(Static("panel", id="activity-panel"))
        await pilot.pause()
        workspace.hide_activity()
        await pilot.pause()
        assert not workspace.query_one("#workspace-actions").display

    _run(scenario)
