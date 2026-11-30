"""Round-trip tests for the TUI remote control socket."""

from __future__ import annotations

import asyncio
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from brave_tui.tui_control.brave_tui_control_cli_commands import TuiControlCliCommands
from brave_tui.tui_control.brave_tui_control_client import TuiControlClient
from brave_tui.tui_dashboard.workspace.brave_tui_command_registry_service import CommandRegistry
from brave_tui.tui_dashboard.workspace.brave_tui_workspace_app import TuiApp
from brave_tui.tui_events.brave_tui_event_bus import EventBus


@pytest.fixture
def short_socket_dir() -> Iterator[Path]:
    # Unix socket paths are limited to about 104 bytes on macOS, so avoid pytest's long tmp paths.
    with tempfile.TemporaryDirectory(prefix="btc-", dir="/tmp") as directory:
        yield Path(directory)


def test_control_socket_reads_screen_and_rejects_bad_requests(short_socket_dir: Path) -> None:
    socket_path = short_socket_dir / "tui-control.sock"
    app = TuiApp(CommandRegistry(), EventBus(), control_socket_path=socket_path)

    async def _scenario() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            client = TuiControlClient(socket_path)

            screen = await asyncio.to_thread(client.send, {"action": "screen"})
            assert screen["ok"] is True
            assert screen["screen"]
            assert str(screen["text"]).strip()

            with pytest.raises(RuntimeError, match="unknown action 'explode'"):
                await asyncio.to_thread(client.send, {"action": "explode"})
            with pytest.raises(RuntimeError, match="'keys' is empty"):
                await asyncio.to_thread(client.send, {"action": "keys", "keys": []})
            with pytest.raises(RuntimeError, match="unknown command 'no:such'"):
                await asyncio.to_thread(client.send, {"action": "command", "command": "no:such"})

    asyncio.run(_scenario())


def test_cli_keys_command_presses_keys_in_running_tui(short_socket_dir: Path) -> None:
    socket_path = short_socket_dir / "tui-control.sock"
    app = TuiApp(CommandRegistry(), EventBus(), control_socket_path=socket_path)
    keys_command = next(
        command for command in TuiControlCliCommands(socket_path).commands() if command.name == "tui:keys"
    )

    async def _scenario() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            result = await asyncio.to_thread(keys_command.handler, {"keys": "escape"})

        assert result.exit_code == 0
        assert result.text == "pressed escape"

    asyncio.run(_scenario())


def test_client_reports_missing_tui_with_fix_hint(short_socket_dir: Path) -> None:
    client = TuiControlClient(short_socket_dir / "absent.sock")

    with pytest.raises(RuntimeError, match="no BRAVE TUI is running.*fix: start BRAVE"):
        client.send({"action": "screen"})
