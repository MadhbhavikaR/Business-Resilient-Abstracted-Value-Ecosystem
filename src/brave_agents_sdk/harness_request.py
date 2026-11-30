"""Portable request sent to any harness."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from brave_agents_sdk.harness_mcp_server import HarnessMcpServer


@dataclass(frozen=True)
class HarnessRequest:
    """One prompt to run in a harness.

    Attributes:
        prompt: Full prompt text.
        timeout_seconds: Wall-clock limit for the invocation.
        model: Model name, or None to use the harness default.
        working_directory: Directory the harness runs in, or None.
        options: Harness-specific options. Only the matching adapter reads them.
        mcp_servers: MCP servers the harness starts for the run. Empty when none.
    """

    prompt: str
    timeout_seconds: float
    model: str | None = None
    working_directory: Path | None = None
    options: dict[str, Any] | None = None
    mcp_servers: tuple[HarnessMcpServer, ...] = ()

    @property
    def allow_all_tools(self) -> bool:
        """Return True only when the caller sets ``allow_all_tools`` to True.

        Tools stay off unless the caller opts in. Both harness adapters read this flag.
        """
        return (self.options or {}).get("allow_all_tools") is True
