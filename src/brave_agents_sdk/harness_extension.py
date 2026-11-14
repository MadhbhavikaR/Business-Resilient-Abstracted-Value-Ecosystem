"""Shared extension base for one harness add-on.

An add-on subclasses this class and implements ``create_adapter``. The base
class wires the adapter, the ``agents.invoke.<harness>`` service, and the
``<harness>:check`` command.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_check_command import HarnessCheckCommand
from brave_agents_sdk.harness_service import HarnessService
from brave_core_sdk import CliCommand, CliExtensionContract, CliInvocation, ExtensionContract

_VERSION = "1.0.0"
_SERVICE_PREFIX = "agents.invoke."


class HarnessExtension(ExtensionContract, ABC):
    """Base class for an add-on that exports one LLM harness.

    Attributes:
        harness_name: Harness identifier, for example ``copilot``.
        executable: Command name the harness runs.
        service_name: Capability key, ``agents.invoke.<harness_name>``.
    """

    def __init__(self, harness_name: str, executable: str) -> None:
        """Declare the add-on identity.

        Args:
            harness_name: Harness identifier. Also the add-on suffix.
            executable: Command name the harness runs.
        """
        self.harness_name = harness_name
        self.executable = executable
        self.service_name = f"{_SERVICE_PREFIX}{harness_name}"
        super().__init__(
            name=f"agents-harness-{harness_name}",
            version=_VERSION,
            capabilities=(self.service_name,),
        )
        self._service: HarnessService | None = None
        self._check: HarnessCheckCommand | None = None

    @abstractmethod
    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        """Build the harness adapter for this add-on.

        Args:
            resolver: Finds the harness executable on PATH.

        Returns:
            The adapter that runs prompts for this harness.
        """

    def on_initialize(self, config: object | None = None) -> None:
        """Build the adapter, the service, and the check command."""
        resolver = CommandResolver()
        self._service = HarnessService(self.create_adapter(resolver))
        self._check = HarnessCheckCommand(self.harness_name, self.executable, resolver)

    def provide_services(self, context: object) -> dict[str, object]:
        """Export the harness service under ``agents.invoke.<harness>``."""
        return {self.service_name: self._require_service()}

    def cli_commands(self) -> tuple[CliCommand, ...]:
        """Return the ``<harness>:check`` command."""
        if self._check is None:
            raise RuntimeError(
                f"{self.name} is not initialized: check command is missing. fix: call on_initialize first."
            )
        return (self._check.command(),)

    def cli_contract(self) -> CliExtensionContract:
        """Describe the headless check command for this add-on."""
        return CliExtensionContract(
            extension_name=self.name,
            strategy="cli-first",
            invocations=(
                CliInvocation(
                    command=(f"brave exec --extension extensions/{self.name} {self.harness_name}:check"),
                    summary=f"Check that the {self.harness_name} executable is on PATH.",
                ),
            ),
        )

    def _require_service(self) -> HarnessService:
        if self._service is None:
            raise RuntimeError(
                f"{self.name} is not initialized: harness service is missing. "
                "fix: call on_initialize before provide_services."
            )
        return self._service
