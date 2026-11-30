"""Headless ``mcp:serve`` and ``mcp:tools`` commands for the brave-mcp extension."""

from __future__ import annotations

from collections.abc import Callable

from brave_core_sdk import CliCatalogService, CliCommand, CliResult

from brave_mcp.brave_mcp_server import BraveMcpServer
from brave_mcp.brave_mcp_tool_registry import BraveMcpToolRegistry


class BraveMcpCliCommands:
    """Declare the two headless commands of the extension.

    Args:
        catalog_provider: Returns the ``cli.catalog`` service. It is called
            when a command runs, because the service is bound after the
            extension is constructed.

    """

    def __init__(self, catalog_provider: Callable[[], CliCatalogService]) -> None:
        """Store the catalog provider."""
        self._catalog_provider = catalog_provider

    def commands(self) -> tuple[CliCommand, ...]:
        """Return ``mcp:serve`` and ``mcp:tools``."""
        return (
            CliCommand(
                name="mcp:serve",
                summary="Serve the headless commands as MCP tools over stdio.",
                handler=self._serve,
            ),
            CliCommand(
                name="mcp:tools",
                summary="List the MCP tools that mcp:serve offers.",
                handler=self._tools,
            ),
        )

    def _serve(self, _inputs: dict[str, str]) -> CliResult:
        BraveMcpServer(self._registry()).run()
        return CliResult(text="")

    def _tools(self, _inputs: dict[str, str]) -> CliResult:
        tools = self._registry().tools
        if not tools:
            return CliResult(text="no MCP tools: no other extension offers commands", data={"tools": []})
        lines = [f"{tool.name}  ({tool.command.name})  {tool.command.summary}" for tool in tools]
        rows = [
            {
                "tool": tool.name,
                "command": tool.command.name,
                "extension": tool.extension_name,
                "summary": tool.command.summary,
            }
            for tool in tools
        ]
        return CliResult(text="\n".join(lines), data={"tools": rows})

    def _registry(self) -> BraveMcpToolRegistry:
        return BraveMcpToolRegistry.from_entries(self._catalog_provider().entries())
