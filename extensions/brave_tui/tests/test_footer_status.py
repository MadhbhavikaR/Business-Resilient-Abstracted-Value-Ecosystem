"""Tests for footer status composition and overflow policy."""

import asyncio

from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_models.brave_tui_footer_icon_contribution import FooterIconContribution
from brave_tui.tui_dashboard.footer.brave_tui_footer_widget import FooterWidget
from brave_tui.tui_dashboard.footer.brave_tui_footer_status_layout_service import FooterStatusLayout
from brave_tui.tui_models.brave_tui_status_contribution import StatusContribution
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp


def test_footer_status_layout_orders_by_priority_and_keeps_hints_visible():
    layout = FooterStatusLayout()
    line = layout.compose(
        message="ready",
        runtime_center="runtime:ok",
        key_hints="Tab:complete /quit",
        contributions=[
            StatusContribution("ext-b", "left", "b", priority=1),
            StatusContribution("ext-a", "left", "a", priority=2),
            StatusContribution("ext-c", "center", "center", priority=1),
        ],
        icons=[],
        width=46,
    )
    lines = line.splitlines()
    assert len(lines) == 3
    assert "Tab:com" in lines[0]
    assert "a" in lines[1]
    assert lines[1].rstrip().endswith("ready")


def test_footer_layout_keeps_help_left_and_status_right() -> None:
    layout = FooterStatusLayout()
    line = layout.compose(
        message="runtime healthy",
        runtime_center="",
        key_hints="Type / for commands. Enter: run.",
        contributions=[],
        icons=[],
        width=80,
    )
    lines = line.splitlines()
    assert lines[0].lstrip().startswith("Type / for")
    assert lines[1].rstrip().endswith("runtime healthy")


def test_footer_widget_accepts_structured_contributions_single_line():
    registry = CommandRegistry()

    async def _scenario() -> None:
        app = TuiApp(registry, EventBus())
        async with app.run_test() as pilot:
            await pilot.pause()
            footer = app.query_one("#footer", FooterWidget)
            footer.set_contributions([StatusContribution("ext-a", "left", "tenant:x", priority=3)])
            footer.set_runtime_center("runtime:ok workflow:wf-1 model:gpt")
            footer.set_key_hints("/contracts:render - Render contract JSON in workspace")
            await pilot.pause()
            assert "/contracts:rend" in footer.rendered_text
            assert "status:ready" not in footer.rendered_text
            assert footer.rendered_text.count("\n") == 2

    asyncio.run(_scenario())


def test_footer_status_layout_preserves_long_error_detail_when_center_empty():
    layout = FooterStatusLayout()
    line = layout.compose(
        message=(
            "invalid input: You cannot use any scope value that is reserved. "
            "your input: ['profile', 'openid']"
        ),
        runtime_center="",
        key_hints="Tab:help",
        contributions=[],
        icons=[],
        width=110,
    )
    assert "reserved" in line.splitlines()[1]
    assert "your input" in line.splitlines()[1]


def test_footer_layout_uses_icon_tooltip_on_help_line() -> None:
    layout = FooterStatusLayout()
    line = layout.compose(
        message="",
        runtime_center="",
        key_hints="Type / for commands. Enter: run.",
        contributions=[],
        icons=[
            FooterIconContribution(
                extension_id="ext-a",
                icon_id="context",
                icon="🧠",
                value="32k",
                tooltip="Context size",
                active=True,
                priority=5,
            )
        ],
        width=80,
    )
    lines = line.splitlines()
    assert lines[0].rstrip().endswith("Context size")
    assert "● 🧠 32k" in lines[2]
