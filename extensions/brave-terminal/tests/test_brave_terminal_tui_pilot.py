"""Textual pilot checks for the shell hooks used by the terminal extension."""

from __future__ import annotations

import asyncio
import io
import os
import re
from pathlib import Path

import pytest
from rich.console import Console
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from brave_tui.tui_events.brave_tui_event_bus import EventBus
from brave_tui.tui_dashboard.workspace.components.bottom_panel import (
    brave_tui_bottom_panel_block as bottom_block,
)
from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_workspace_bottom_panel import (
    WorkspaceBottomPanel,
)
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from doubles.extensions.brave_terminal.loop_sdk import LoopSdk
from doubles.extensions.brave_terminal.stub_bus import StubBus
from brave_terminal.brave_terminal_allowed_programs_store import TerminalAllowedProgramsStore
from brave_terminal.brave_terminal_blocking_command_handler import BlockingCommandHandler
from brave_terminal.brave_terminal_command_runner import CommandRunner
from brave_terminal.brave_terminal_settings import TerminalSettings

BottomPanelBlock = bottom_block.BottomPanelBlock


def _panel_text(panel: WorkspaceBottomPanel) -> str:
    container = panel.query_one("#workspace-bottom-panel-text", VerticalScroll)
    console = Console(
        file=io.StringIO(),
        width=container.scrollable_content_region.width or 80,
        color_system=None,
        record=True,
    )
    for widget in panel.query("#workspace-bottom-panel-text Static"):
        if not widget.has_class("bottom-panel-copy"):
            console.print(widget.content)
    return console.export_text(styles=False).rstrip("\n")


def _box(panel: WorkspaceBottomPanel) -> Static:
    return panel.query_one("#workspace-bottom-panel-text .bottom-panel-box", Static)


def _rows(text: str) -> set[str]:
    return {line.strip(" │") for line in text.splitlines()}


def _squashed(text: str) -> str:
    """Drop whitespace and box characters so wrapped text still matches a phrase."""
    return re.sub(r"[\s│╭╮╰╯─]+", "", text)


def test_prefix_dispatch_and_read_only_lock_and_bottom_panel() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        received: list[str] = []
        app.register_input_prefix("!", lambda _app, raw: received.append(raw))
        async with app.run_test() as pilot:
            command_input = app.query_one("#command-input", Input)
            command_input.focus()
            command_input.value = "!echo hi"
            await pilot.press("enter")
            await pilot.pause()
            assert received == ["!echo hi"]

            app.set_command_center_read_only(True)
            await pilot.pause()
            assert command_input.disabled is True
            app.set_command_center_read_only(False)
            await pilot.pause()
            assert command_input.disabled is False

            app.show_bottom_panel("! echo hi", "hi\n[exit code 0]")
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            assert panel.display is True
            assert "hi" in _panel_text(panel)
            app.hide_bottom_panel()
            await pilot.pause()
            assert panel.display is False

    asyncio.run(scenario())


@pytest.mark.skipif(os.name == "nt", reason="live terminals need POSIX pseudo-terminals")
def test_blocking_command_hides_command_center_and_restores_it_when_it_ends(tmp_path: Path) -> None:
    class _NoPresenter:
        def present_start_failure(self, command: str, message: str) -> None:
            raise AssertionError(message)

        def present_refusal(self, command: str, reason: str) -> None:
            raise AssertionError(reason)

    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        settings = TerminalSettings(interactive_commands=("sh",))
        handler = BlockingCommandHandler(
            LoopSdk(app),
            "brave-terminal",
            CommandRunner(),
            _NoPresenter(),
            settings,
            TerminalAllowedProgramsStore(tmp_path / "allowed.json"),
        )
        async with app.run_test() as pilot:
            await pilot.pause()
            center = app.query_one("#command-center")
            handler(app, "!!sh -c 'sleep 0.3; exit 3'")
            await pilot.pause()
            assert center.display is False
            for _ in range(100):
                if center.display:
                    break
                await asyncio.sleep(0.05)
            await pilot.pause()
            assert center.display is True

    asyncio.run(scenario())

    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            assert panel.display is True
            assert _panel_text(panel) == "No output yet."

    asyncio.run(scenario())


def test_workspace_activity_panel_lifecycle_suspends_bottom_panel() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            activity = app.query_one("#workspace-activity")
            assert panel.display is True

            app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
            await pilot.pause()
            assert activity.display is True
            assert panel.display is False

            await pilot.press("escape")
            await pilot.pause()
            assert activity.display is False
            assert panel.display is True

            for _ in range(2):
                app.open_logs_page([{"timestamp": "-", "level": "INFO", "logger": "t", "message": "m"}])
                await pilot.pause()
            assert len(app.query("#logs-page")) == 1

            app.open_notifications_page([{"id": "n1", "read": False, "text": "n"}])
            await pilot.pause()
            assert len(app.query("#notifications-page")) == 1
            assert not app.query("#logs-page")

            app.clear_workspace()
            await pilot.pause()
            assert activity.display is False
            assert panel.display is True

    asyncio.run(scenario())

    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        body = "\n".join(f"line {n}" for n in range(1, 16))
        async with app.run_test() as pilot:
            await pilot.pause()
            app.append_bottom_panel(
                BottomPanelBlock(
                    header="> seq 15",
                    body=body,
                    footer="[exit code 0]",
                    preview_lines=10,
                )
            )
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            assert panel.display is True

            app.push_screen(ModalScreen())
            await pilot.pause()
            await pilot.pause()
            assert panel.display is False

            await pilot.press("ctrl+o")
            await pilot.pause()
            assert "line 1" not in _rows(_panel_text(panel))

            app.append_bottom_panel(BottomPanelBlock(header="> date", body="Mon", footer="[exit code 0]"))
            await pilot.pause()
            assert panel.display is False

            app.pop_screen()
            await pilot.pause()
            await pilot.pause()
            assert panel.display is True
            assert "> date" in _panel_text(panel)
            assert "line 1" not in _rows(_panel_text(panel))

    asyncio.run(scenario())


def test_bottom_panel_hides_while_workspace_page_is_loaded_and_renders_after_unload() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.append_bottom_panel(BottomPanelBlock(header="> before", body="kept", footer="[exit code 0]"))
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            assert panel.display is True

            app.render_workspace_markdown("Extension screen", "# Hello")
            await pilot.pause()
            assert panel.display is False

            await pilot.press("ctrl+o")
            app.append_bottom_panel(
                BottomPanelBlock(header="> hidden", body="captured", footer="[exit code 0]")
            )
            await pilot.pause()
            assert panel.display is False
            assert panel._redraw_pending is True

            app.clear_workspace()
            await pilot.pause()
            await pilot.pause()
            assert panel.display is True
            assert panel._redraw_pending is False
            text = _panel_text(panel)
            assert "> before" in text
            assert "> hidden" in text
            assert "captured" in text

    asyncio.run(scenario())


def test_every_screen_kind_hides_the_bottom_panel_through_one_sync() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)

            app.render_extension_json("Extension JSON", {"a": 1})
            await pilot.pause()
            assert panel.display is False

            app.render_workspace_layout("Layout", {"type": "markdown", "text": "x"})
            await pilot.pause()
            assert panel.display is False

            app.clear_workspace()
            await pilot.pause()
            assert panel.display is True

            app.render_workspace_markdown("Page", "# Page")
            await pilot.pause()
            assert panel.display is False
            app.clear_workspace()
            await pilot.pause()
            assert panel.display is True

    asyncio.run(scenario())


def test_long_output_collapses_and_ctrl_o_expands() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        body = "\n".join(f"line {n}" for n in range(1, 16))
        # Matches on squashed text, so the result does not depend on the terminal width.
        async with app.run_test() as pilot:
            await pilot.pause()
            app.append_bottom_panel(
                BottomPanelBlock(
                    header="> seq 15",
                    body=body,
                    footer="[exit code 0]",
                    preview_lines=10,
                    notice="Output truncated. Full output: /tmp/x.log",
                )
            )
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            collapsed = _panel_text(panel)
            assert "> seq 15" in collapsed
            assert "line 15" in collapsed
            assert "line 1" not in _rows(collapsed)
            assert _squashed("Full output: /tmp/x.log") in _squashed(collapsed)
            assert _squashed("ctrl+o: expand/collapse") in _squashed(collapsed)

            await pilot.press("ctrl+o")
            await pilot.pause()
            assert "line 1" in _rows(_panel_text(panel))

            await pilot.press("ctrl+o")
            await pilot.pause()
            assert "line 1" not in _rows(_panel_text(panel))

    asyncio.run(scenario())


def test_ctrl_o_hint_hidden_when_output_fits() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test() as pilot:
            await pilot.pause()
            app.append_bottom_panel(
                BottomPanelBlock(
                    header="> echo hi",
                    body="hi",
                    footer="[exit code 0]",
                    preview_lines=10,
                )
            )
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            assert "> echo hi" in _panel_text(panel)
            assert "ctrl+o" not in _panel_text(panel)

    asyncio.run(scenario())


def test_transcript_box_spans_full_panel_width() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test(size=(140, 40)) as pilot:
            app.append_bottom_panel(BottomPanelBlock(header="> date", body="Mon", footer="[exit code 0]"))
            await pilot.pause()
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            container = panel.query_one("#workspace-bottom-panel-text", VerticalScroll)
            assert _box(panel).size.width == container.scrollable_content_region.width

    asyncio.run(scenario())


def test_transcript_box_respans_after_terminal_resize() -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test(size=(140, 40)) as pilot:
            app.append_bottom_panel(BottomPanelBlock(header="> date", body="Mon", footer="[exit code 0]"))
            await pilot.pause()
            await pilot.resize_terminal(100, 40)
            await pilot.pause()
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            container = panel.query_one("#workspace-bottom-panel-text", VerticalScroll)
            assert _box(panel).size.width == container.scrollable_content_region.width

    asyncio.run(scenario())


def test_copy_control_copies_whole_block_as_plain_text(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        async with app.run_test(size=(140, 40)) as pilot:
            block = BottomPanelBlock(header="> date", body="\x1b[31mMon\x1b[0m", footer="[exit code 0]")
            app.append_bottom_panel(block)
            await pilot.pause()
            await pilot.pause()
            panel = app.query_one(WorkspaceBottomPanel)
            copied: list[str] = []
            monkeypatch.setattr(
                "brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_bottom_panel_copy_button.write_system_clipboard",
                lambda text: copied.append(text) or True,
            )
            await pilot.click(".bottom-panel-copy")
            await pilot.pause()
            assert copied == ["> date\nMon\n[exit code 0]"]
            assert panel.query(".bottom-panel-copy")

    asyncio.run(scenario())


def test_inline_bang_replaces_segment_in_command_center_on_submit() -> None:
    import os

    import pytest
    from brave_terminal.brave_terminal_bang_command_handler import BangCommandHandler
    from brave_terminal.brave_terminal_command_runner import CommandRunner
    from brave_terminal.brave_terminal_output_file_store import OutputFileStore
    from brave_terminal.brave_terminal_output_presenter import OutputPresenter
    from brave_terminal.brave_terminal_purge_scheduler import TtlPurgeScheduler
    from brave_terminal.brave_terminal_output_channel import TerminalOutputChannel
    from brave_terminal.brave_terminal_settings import TerminalSettings

    if os.name == "nt":
        pytest.skip("uses POSIX shell commands")

    async def scenario() -> None:
        app = TuiApp(CommandRegistry(), EventBus(), footer_rows=1)
        settings = TerminalSettings(show_bang_in_terminal=False)
        sdk = LoopSdk(app)
        bus = StubBus()
        channel = TerminalOutputChannel(bus, ttl_seconds=10)
        presenter = OutputPresenter(sdk, OutputFileStore(10), settings)
        bang = BangCommandHandler(sdk, "brave-terminal", CommandRunner(), channel, presenter, settings)
        purge = TtlPurgeScheduler(sdk, "brave-terminal", lambda *_a, **_k: asyncio.sleep(0))
        app.register_inline_prefix("!", purge.guard(bang.expand_inline))

        async with app.run_test() as pilot:
            command_input = app.query_one("#command-input", Input)
            command_input.focus()
            command_input.value = "/command !printf hi"
            await pilot.press("enter")
            for _ in range(20):
                await pilot.pause(0.05)
                if command_input.value == "/command hi":
                    break
            assert command_input.value == "/command hi"

    asyncio.run(scenario())
