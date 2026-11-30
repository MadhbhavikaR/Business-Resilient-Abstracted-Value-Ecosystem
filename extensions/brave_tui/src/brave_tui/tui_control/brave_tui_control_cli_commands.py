"""Headless CLI commands that drive the running BRAVE TUI."""

from __future__ import annotations

import shlex
from collections.abc import Mapping
from pathlib import Path

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_tui.tui_control.brave_tui_control_client import TuiControlClient


class TuiControlCliCommands:
    """Build the tui:screen, tui:keys, and tui:command commands."""

    def __init__(self, socket_path: Path) -> None:
        """Store the control socket path."""
        self._client = TuiControlClient(socket_path)

    def commands(self) -> tuple[CliCommand, ...]:
        """Return the three TUI control commands."""
        return (
            CliCommand(
                name="tui:screen",
                summary="Read the screen text of the running BRAVE TUI.",
                handler=self._screen,
            ),
            CliCommand(
                name="tui:keys",
                summary="Press keys in the running BRAVE TUI.",
                handler=self._keys,
                parameters=(
                    CliParameter(
                        name="keys",
                        description="Textual key names separated by spaces, e.g. 'ctrl+r escape'.",
                        required=True,
                    ),
                ),
            ),
            CliCommand(
                name="tui:command",
                summary="Run a command in the running BRAVE TUI command center.",
                handler=self._command,
                parameters=(
                    CliParameter(
                        name="command", description="Command name, e.g. 'workflow:list'.", required=True
                    ),
                    CliParameter(
                        name="args",
                        description="Arguments separated by spaces. Quote values that contain spaces.",
                    ),
                ),
            ),
        )

    def _screen(self, _inputs: Mapping[str, str]) -> CliResult:
        try:
            reply = self._client.send({"action": "screen"})
        except RuntimeError as error:
            return _failure(error)
        return CliResult(text=str(reply["text"]), data={"screen": reply["screen"], "text": reply["text"]})

    def _keys(self, inputs: Mapping[str, str]) -> CliResult:
        keys = inputs["keys"].split()
        try:
            self._client.send({"action": "keys", "keys": keys})
        except RuntimeError as error:
            return _failure(error)
        return CliResult(text=f"pressed {' '.join(keys)}")

    def _command(self, inputs: Mapping[str, str]) -> CliResult:
        command = inputs["command"]
        args = shlex.split(inputs.get("args", ""))
        try:
            self._client.send({"action": "command", "command": command, "args": args})
        except RuntimeError as error:
            return _failure(error)
        return CliResult(text=f"ran {' '.join([command, *args])}")


def _failure(error: RuntimeError) -> CliResult:
    return CliResult(text=str(error), exit_code=1)
