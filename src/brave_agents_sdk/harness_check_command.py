"""Builds the ``<harness>:check`` headless command for one harness add-on."""

from __future__ import annotations

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_unavailable_error import HarnessUnavailableError
from brave_core_sdk import CliCommand, CliResult

_EXIT_OK = 0
_EXIT_UNAVAILABLE = 1


class HarnessCheckCommand:
    """Checks that the executable of one harness is on PATH.

    Attributes:
        harness_name: Harness identifier, used as the command group.
        executable: Command name or path the harness runs.
    """

    def __init__(self, harness_name: str, executable: str, resolver: CommandResolver) -> None:
        """Store the harness identity and the resolver.

        Args:
            harness_name: Harness identifier, for example ``copilot``.
            executable: Command name the harness runs, for example ``copilot``.
            resolver: Finds the executable on PATH.
        """
        self.harness_name = harness_name
        self.executable = executable
        self._resolver = resolver

    def command(self) -> CliCommand:
        """Return the ``<harness>:check`` command."""
        return CliCommand(
            name=f"{self.harness_name}:check",
            summary=f"Check that the {self.harness_name} harness executable is on PATH",
            handler=self._check,
        )

    def _check(self, _args: dict[str, str]) -> CliResult:
        try:
            path = self._resolver.resolve(self.executable)
        except HarnessUnavailableError as error:
            return CliResult(
                text=f"{error}\nfix: install {self.executable} and add it to PATH",
                data={"harness": self.harness_name, "executable": self.executable, "path": None},
                exit_code=_EXIT_UNAVAILABLE,
            )
        return CliResult(
            text=f"{self.harness_name}: {path}",
            data={"harness": self.harness_name, "executable": self.executable, "path": path},
            exit_code=_EXIT_OK,
        )
