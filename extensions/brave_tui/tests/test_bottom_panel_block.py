"""Bottom panel entries render ANSI colour from command output instead of raw escape codes."""

from __future__ import annotations

import io

import pytest
from rich.console import Console
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block import (
    BottomPanelBlock,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_transcript import (
    BottomPanelTranscript,
)


def _render_plain(block: BottomPanelBlock) -> str:
    console = Console(file=io.StringIO(), width=80, force_terminal=False, color_system=None)
    console.print(block.render(expanded=True))
    return console.file.getvalue()


def test_bottom_panel_block_renders_ansi_body_as_styled_text() -> None:
    block = BottomPanelBlock(
        header="> ls",
        body="\x1b[31mred-file\x1b[0m\nplain",
        footer="[exit code 0]",
    )

    rendered = _render_plain(block)

    assert "red-file" in rendered
    assert "plain" in rendered
    assert "\x1b" not in rendered
    assert "[31m" not in rendered


def test_transcript_replace_last_updates_one_block_instead_of_adding_one() -> None:
    transcript = BottomPanelTranscript()
    transcript.append(BottomPanelBlock(header="copilot: Say T", body="", footer="running"))

    transcript.replace_last(BottomPanelBlock(header="copilot: Say T", body="T", footer="completed"))

    snapshot = transcript.snapshot()
    assert len(snapshot) == 1
    assert snapshot[0]["footer"] == "completed"
    assert snapshot[0]["body"] == "T"


def test_output_box_selection_extracts_rendered_text() -> None:
    import asyncio

    from textual.selection import Selection

    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block_view import (
        BottomPanelBox,
    )
    from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_workspace_bottom_panel import (
        WorkspaceBottomPanel,
    )
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test(size=(140, 40)) as pilot:
            app.append_bottom_panel(
                BottomPanelBlock(header="> ls", body="alpha\ngamma", footer="[exit code 0]")
            )
            await pilot.pause()
            await pilot.pause()
            box = app.query_one(WorkspaceBottomPanel).query_one(BottomPanelBox)
            selected = box.get_selection(Selection(None, None))
            assert selected is not None
            text = selected[0]
            assert "> ls" in text
            assert "alpha" in text
            assert "gamma" in text
            assert "[exit code 0]" in text

    asyncio.run(_scenario())


def test_transcript_expands_only_the_selected_block() -> None:
    transcript = BottomPanelTranscript()
    transcript.append(BottomPanelBlock(header="> a", body="a"))
    transcript.append(BottomPanelBlock(header="> b", body="b"))

    transcript.select_and_toggle(0)

    assert [expanded for _, expanded in transcript.entries()] == [True, False]
    transcript.toggle_selected()
    assert [expanded for _, expanded in transcript.entries()] == [False, False]


def test_transcript_ctrl_o_without_selection_toggles_newest_block() -> None:
    transcript = BottomPanelTranscript()
    transcript.append(BottomPanelBlock(header="> a", body="a"))
    transcript.append(BottomPanelBlock(header="> b", body="b"))

    transcript.toggle_selected()

    assert [expanded for _, expanded in transcript.entries()] == [False, True]


def test_transcript_selection_follows_block_after_oldest_is_dropped() -> None:
    transcript = BottomPanelTranscript(max_blocks=2)
    transcript.append(BottomPanelBlock(header="> a", body="a"))
    transcript.append(BottomPanelBlock(header="> b", body="b"))
    transcript.select_and_toggle(1)

    transcript.append(BottomPanelBlock(header="> c", body="c"))

    assert [block.header for block, _ in transcript.entries()] == ["> b", "> c"]
    assert [expanded for _, expanded in transcript.entries()] == [True, False]
    transcript.toggle_selected()
    assert [expanded for _, expanded in transcript.entries()] == [False, False]


def test_clicking_output_box_toggles_expansion_and_ctrl_y_copies_newest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import asyncio

    from brave_tui.tui_dashboard.workspace import brave_tui_workspace_app
    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_block_view import (
        BottomPanelBox,
    )
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        copied: list[str] = []
        monkeypatch.setattr(
            brave_tui_workspace_app,
            "write_system_clipboard",
            lambda text: copied.append(text) or True,
        )
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            workspace = app.query_one("#workspace", WorkspaceWidget)
            body = "\n".join(f"line {index}" for index in range(40))
            app.append_bottom_panel(BottomPanelBlock(header="> echo", body=body, footer="[exit code 0]"))
            await pilot.pause()
            transcript = workspace._bottom_panel._transcript
            assert transcript.entries()[0][1] is False

            box = workspace._bottom_panel.query_one(BottomPanelBox)
            panel_region = workspace._bottom_panel.region
            await pilot.pause()
            assert box.region.contains(panel_region.x + 5, panel_region.y + 2)
            await pilot.click(offset=(panel_region.x + 5, panel_region.y + 2))
            await pilot.pause()
            assert transcript.entries()[0][1] is True

            await pilot.press("ctrl+y")
            await pilot.pause()
            assert len(copied) == 1
            assert "line 39" in copied[0]

    asyncio.run(_scenario())


def test_streamed_output_patches_boxes_without_remounting_earlier_ones() -> None:
    import asyncio

    from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
    from brave_tui.tui_dashboard.workspace.brave_tui_workspace_widget import WorkspaceWidget
    from brave_tui.tui_events.brave_tui_event_bus import EventBus

    async def _scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus())
        async with app.run_test(size=(120, 50)) as pilot:
            await pilot.pause()
            panel = app.query_one("#workspace", WorkspaceWidget)._bottom_panel
            for index in range(3):
                panel.append_block(BottomPanelBlock(header=f"> cmd {index}", body=f"out {index}"))
            await pilot.pause()
            earlier = panel._block_views()

            panel.append_block(BottomPanelBlock(header="> stream", body="first"))
            await pilot.pause()
            views = panel._block_views()
            assert len(views) == 4
            assert all(view is kept for view, kept in zip(earlier, views, strict=False))

            streamed = views[-1]
            panel.replace_last_block(BottomPanelBlock(header="> stream", body="first\nsecond"))
            await pilot.pause()
            assert panel._block_views()[-1] is streamed
            assert "second" in streamed._block.plain_text()

            for index in range(100):
                panel.append_block(BottomPanelBlock(header=f"> bulk {index}", body="x"))
            await pilot.pause()
            views = panel._block_views()
            assert len(views) == 100
            assert [view._index for view in views] == list(range(100))
            assert "> bulk 99" in views[-1]._block.plain_text()

    asyncio.run(_scenario())
