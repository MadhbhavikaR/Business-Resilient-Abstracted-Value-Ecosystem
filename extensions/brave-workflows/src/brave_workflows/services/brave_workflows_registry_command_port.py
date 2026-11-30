"""Runs only commands that a started extension declares on the command line."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from brave_core_sdk.cli_command import CliCommand
from brave_workflows.workflow.brave_workflows_command_port import CommandPort
from brave_workflows.workflow.brave_workflows_workflow_step_error import WorkflowStepError

CommandSource = Callable[[], Iterable[CliCommand]]


class RegistryCommandPort(CommandPort):
    """Dispatches a workflow command to the CLI command registry.

    The registry is read on each call. Hot-reloaded extensions therefore
    appear without a restart. The TUI and the ``brave exec`` CLI read the
    same registry, so both see the same commands.

    Args:
        commands: Returns the current CLI commands.
    """

    def __init__(self, commands: CommandSource) -> None:
        self._commands = commands

    def execute(self, command: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a registered command and return its result.

        Raises:
            WorkflowStepError: When the command is not registered, the inputs
                are invalid, or the command exits with a non-zero code.
        """
        target = self._find(command)
        supplied = {name: _as_text(command, name, value) for name, value in arguments.items()}
        try:
            result = target.invoke(supplied)
        except ValueError as exc:
            raise WorkflowStepError(f"command '{command}' rejected its inputs: {exc}") from exc
        except RuntimeError as exc:
            raise WorkflowStepError(f"command '{command}' failed: {exc}") from exc
        if result.exit_code != 0:
            raise WorkflowStepError(f"command '{command}' exited with code {result.exit_code}: {result.text}")
        return {"text": result.text, "data": dict(result.data), "exit_code": result.exit_code}

    def _find(self, command: str) -> CliCommand:
        for candidate in self._commands():
            if candidate.name == command:
                return candidate
        raise WorkflowStepError(
            f"command '{command}' is not registered. "
            "fix: start the extension that declares it, or check 'brave exec --list'"
        )


def _as_text(command: str, name: str, value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (str, int, float)):
        return str(value)
    raise WorkflowStepError(
        f"command '{command}' input {name!r} must be a string, number, or boolean. fix: pass a scalar value"
    )
