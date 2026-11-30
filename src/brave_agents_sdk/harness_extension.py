"""Shared extension base for one harness add-on.

An add-on subclasses this class and implements ``create_adapter``. The base
class wires the adapter, the ``agents.invoke.<harness>`` service, and the
``<harness>:check`` command.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from abc import ABC, abstractmethod

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_agents_settings import HarnessAgentsSettings
from brave_agents_sdk.harness_ask_controller import HarnessAskController
from brave_agents_sdk.harness_check_command import HarnessCheckCommand
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_question_bridge import DEFAULT_POPUP_WAIT_SECONDS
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

    def __init__(self, harness_name: str, executable: str, name: str | None = None) -> None:
        """Declare the add-on identity.

        Args:
            harness_name: Harness identifier. Also the add-on suffix.
            executable: Command name the harness runs.
            name: Extension name. Defaults to ``brave-harness-<harness_name>``.
        """
        self.harness_name = harness_name
        self.executable = executable
        self.service_name = f"{_SERVICE_PREFIX}{harness_name}"
        super().__init__(
            name=name or f"brave-harness-{harness_name}",
            version=_VERSION,
            capabilities=(self.service_name,),
        )
        self._service: HarnessService | None = None
        self._check: HarnessCheckCommand | None = None
        self._ask: HarnessAskController | None = None
        self._host_services: Mapping[str, Any] = {}
        self.agents_settings: HarnessAgentsSettings = HarnessAgentsSettings()
        self.popup_wait_seconds: float = DEFAULT_POPUP_WAIT_SECONDS

    @abstractmethod
    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        """Build the harness adapter for this add-on.

        Args:
            resolver: Finds the harness executable on PATH.

        Returns:
            The adapter that runs prompts for this harness.
        """

    def on_initialize(self, config: object | None = None) -> None:
        """Read the shared agents settings, then build the adapter, service, check, and ask controller."""
        agents_section = config.get("agents") if isinstance(config, Mapping) else None
        self.agents_settings = HarnessAgentsSettings.from_section(agents_section or {})
        self.popup_wait_seconds = self.agents_settings.popup_wait_seconds
        resolver = CommandResolver()
        self._service = HarnessService(self.create_adapter(resolver), self._resolve_secret_ref)
        self._check = HarnessCheckCommand(self.harness_name, self.executable, resolver)
        self._ask = HarnessAskController(self._service, self.harness_name, self.popup_wait_seconds)

    def provide_services(self, context: object) -> dict[str, object]:
        """Export the harness service and register ``/<harness>`` when a TUI exists."""
        if self._ask is None:
            raise RuntimeError(
                f"{self.name} is not initialized: ask controller is missing. "
                "fix: call on_initialize before provide_services."
            )
        services = getattr(context, "services", None)
        # Keep the live registry view. Do not use `or`: an empty registry is falsy.
        self._host_services = services if services is not None else {}
        self._ask.register(self._host_services)
        return {self.service_name: self._require_service()}

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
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

    def _resolve_secret_ref(self, reference: str) -> str:
        """Resolve ``auth:<provider>`` through the host auth service. Other schemes fail.

        Look up auth here, not at start. The service is optional and may register after this harness.
        """
        scheme, _, provider = reference.partition(":")
        if scheme != "auth" or not provider:
            raise HarnessError(f"secret reference '{reference}' is not supported. fix: use auth:<provider>.")
        auth = self._host_services.get("auth") if "auth" in self._host_services else None
        if auth is None:
            raise HarnessError(
                f"secret reference '{reference}' needs the auth service. fix: enable the auth extension."
            )
        return str(auth.get_access_token(provider))
