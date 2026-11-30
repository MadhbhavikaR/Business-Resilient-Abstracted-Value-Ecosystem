"""Serve the BRAVE command tools over MCP stdio."""

from __future__ import annotations

import asyncio
import logging

from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
    Tool,
)

from brave_mcp.brave_mcp_tool import BraveMcpTool
from brave_mcp.brave_mcp_tool_registry import BraveMcpToolRegistry

_logger = logging.getLogger(__name__)
_SERVER_NAME = "brave-mcp"
_SERVER_VERSION = "0.1.0"


class BraveMcpServer:
    """Offer each registry tool to MCP clients over stdin and stdout.

    Args:
        registry: The tools to offer.

    """

    def __init__(self, registry: BraveMcpToolRegistry) -> None:
        """Store the tool registry."""
        self._registry = registry

    def run(self) -> None:
        """Serve MCP requests until the client closes stdin."""
        asyncio.run(self._serve())

    async def list_tools(self) -> ListToolsResult:
        """Return one MCP tool for each registry entry."""
        return ListToolsResult(tools=[self._mcp_tool(tool) for tool in self._registry.tools])

    async def call_tool(self, name: str, arguments: dict[str, object] | None) -> CallToolResult:
        """Run the command behind a tool and return its output.

        Invalid input, an unknown tool, and a failing command all return an
        error result. The server keeps running.
        """
        tool = self._registry.get(name)
        if tool is None:
            return _error(f"unknown tool {name!r}. fix: call tools/list to see the tool names")
        try:
            inputs = tool.to_inputs(arguments or {})
            result = await asyncio.to_thread(tool.command.invoke, inputs)
        except ValueError as error:
            return _error(str(error))
        except Exception:
            _logger.exception("tool %s failed", name)
            return _error(f"command {tool.command.name} failed; see the server log on stderr")
        if result.exit_code != 0:
            return _error(result.text or f"command {tool.command.name} exited with {result.exit_code}")
        return CallToolResult(
            content=[TextContent(text=result.text)],
            structured_content=result.data or None,
            is_error=False,
        )

    def build_server(self) -> Server:
        """Return the MCP protocol server that wraps this tool registry."""
        return Server(
            _SERVER_NAME,
            version=_SERVER_VERSION,
            on_list_tools=self._on_list_tools,
            on_call_tool=self._on_call_tool,
        )

    async def _serve(self) -> None:
        server = self.build_server()
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())

    async def _on_list_tools(
        self, _context: ServerRequestContext, _params: PaginatedRequestParams | None
    ) -> ListToolsResult:
        return await self.list_tools()

    async def _on_call_tool(
        self, _context: ServerRequestContext, params: CallToolRequestParams
    ) -> CallToolResult:
        return await self.call_tool(params.name, params.arguments)

    @staticmethod
    def _mcp_tool(tool: BraveMcpTool) -> Tool:
        return Tool(name=tool.name, description=tool.command.summary, input_schema=tool.input_schema())


def _error(message: str) -> CallToolResult:
    return CallToolResult(content=[TextContent(text=message)], is_error=True)
