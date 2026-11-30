"""Feature flags that a harness adapter declares."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HarnessCapabilities:
    """Features that one harness supports. The workflow adapts to these flags.

    Attributes:
        streaming: The harness emits text deltas before the final answer.
        cancel: The harness stops a running prompt on request.
        structured_output: The harness enforces an output schema itself.
        tool_calls: The harness reports tool calls as events.
        resume: The harness continues a previous session.
        mcp_servers: The harness starts the MCP servers in ``mcp_servers`` of each request.
    """

    streaming: bool = False
    cancel: bool = False
    structured_output: bool = False
    tool_calls: bool = False
    resume: bool = False
    mcp_servers: bool = False
