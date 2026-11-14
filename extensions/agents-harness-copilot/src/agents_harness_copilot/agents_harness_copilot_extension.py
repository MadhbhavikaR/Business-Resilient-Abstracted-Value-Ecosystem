"""BRAVE entry point for the Copilot CLI harness."""

from __future__ import annotations

from agents_harness_copilot.agents_harness_copilot_copilot_cli_adapter import CopilotCliAdapter
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_extension import HarnessExtension

_COPILOT_EXECUTABLE = "copilot"


class CopilotHarnessExtension(HarnessExtension):
    """Exports ``agents.invoke.copilot`` backed by the Copilot CLI."""

    def __init__(self) -> None:
        super().__init__(harness_name="copilot", executable=_COPILOT_EXECUTABLE)

    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        return CopilotCliAdapter(resolver, executable=self.executable)
