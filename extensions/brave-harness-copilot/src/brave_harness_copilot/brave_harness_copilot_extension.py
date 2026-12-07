"""BRAVE entry point for the Copilot CLI harness."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_extension import HarnessExtension
from brave_harness_copilot.brave_harness_copilot_acp_adapter import CopilotAcpAdapter
from brave_harness_copilot.brave_harness_copilot_mode_command import CopilotModeCommand
from brave_harness_copilot.brave_harness_copilot_reset_allowed_tools_command import (
    CopilotResetAllowedToolsCommand,
)

_COPILOT_EXECUTABLE = "copilot"


class CopilotHarnessExtension(HarnessExtension):
    """Exports ``agents.invoke.copilot`` backed by ``copilot --acp`` and the ``/copilot`` TUI commands."""

    def __init__(self) -> None:
        super().__init__(harness_name="copilot", executable=_COPILOT_EXECUTABLE)
        self._adapter: CopilotAcpAdapter | None = None
        self._mode: CopilotModeCommand | None = None
        self._reset_allowed_tools = CopilotResetAllowedToolsCommand()

    def on_initialize(self, config: object | None = None) -> None:
        """Build the adapter and the commands from the settings."""
        super().on_initialize(config)
        if self._adapter is None:
            raise RuntimeError(
                f"{self.name} is not initialized: adapter is missing. fix: check create_adapter."
            )
        self._mode = CopilotModeCommand(self._adapter)

    def on_stop(self) -> None:
        """Stop the persistent Copilot process during extension shutdown."""
        if self._adapter is not None:
            self._adapter.close()

    def provide_services(self, context: object) -> dict[str, object]:
        """Export the harness service and register the ``/copilot`` commands when a TUI exists."""
        services = super().provide_services(context)
        if self._mode is None:
            raise RuntimeError(
                f"{self.name} is not initialized: mode command is missing. fix: call on_initialize first."
            )
        host_services: Mapping[str, Any] = getattr(context, "services", None) or {}
        self._mode.register(host_services)
        self._reset_allowed_tools.register(host_services)
        return services

    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        self._adapter = CopilotAcpAdapter(
            resolver,
            executable=self.executable,
            handoff_retention_days=self.agents_settings.handoff_retention_days,
            stop_wait_seconds=self.agents_settings.stop_wait_seconds,
            model_cache_ttl_seconds=self.agents_settings.model_cache_ttl_seconds,
        )
        return self._adapter
