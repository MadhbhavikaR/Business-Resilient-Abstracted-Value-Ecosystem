"""BRAVE entry point for the pi RPC harness."""

from __future__ import annotations

from agents_harness_pi.agents_harness_pi_pi_rpc_adapter import PiRpcAdapter
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import HarnessAdapter
from brave_agents_sdk.harness_extension import HarnessExtension

_PI_EXECUTABLE = "pi"


class PiHarnessExtension(HarnessExtension):
    """Exports ``agents.invoke.pi`` backed by pi RPC mode."""

    def __init__(self) -> None:
        super().__init__(harness_name="pi", executable=_PI_EXECUTABLE)

    def create_adapter(self, resolver: CommandResolver) -> HarnessAdapter:
        return PiRpcAdapter(resolver, executable=self.executable)
