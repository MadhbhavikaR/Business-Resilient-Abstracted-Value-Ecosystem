"""Headless CLI command for the terminal extension."""

from __future__ import annotations

import asyncio

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_terminal.brave_terminal_command_runner import CommandRunner

_EXIT_TIMEOUT = 124
_EXIT_UNKNOWN = 1


class TerminalCliCommands:
    """Build the terminal CLI commands. The command runner does the work."""

    def __init__(self, runner: CommandRunner, default_timeout_seconds: float) -> None:
        self._runner = runner
        self._default_timeout = default_timeout_seconds

    def commands(self) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="terminal:run",
                summary="Run one shell command and print its output and exit code",
                parameters=(
                    CliParameter(
                        name="command",
                        description="Shell command line to run",
                        required=True,
                        positional=True,
                    ),
                    CliParameter(
                        name="timeout",
                        description="Seconds before the command is stopped",
                        default=str(self._default_timeout),
                    ),
                ),
                handler=self._run,
            ),
        )

    def _run(self, args: dict[str, str]) -> CliResult:
        timeout = float(args["timeout"])
        result = asyncio.run(self._runner.run(args["command"], timeout))
        if result.timed_out:
            exit_code = _EXIT_TIMEOUT
        elif result.exit_code is None:
            exit_code = _EXIT_UNKNOWN
        else:
            exit_code = result.exit_code
        return CliResult(
            text=result.output,
            data={
                "exit_code": result.exit_code,
                "timed_out": result.timed_out,
                "output": result.output,
            },
            exit_code=exit_code,
        )
