"""Tests for the brave-mcp tool mapping, server results, and MCP protocol."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from brave_core_sdk import CliCatalogEntry, CliCommand, CliParameter, CliResult
from mcp.client.session import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

from brave_mcp.brave_mcp_server import BraveMcpServer
from brave_mcp.brave_mcp_tool_registry import BraveMcpToolRegistry


def _command(name: str, *parameters: CliParameter) -> CliCommand:
    return CliCommand(
        name=name,
        summary=f"Run {name}.",
        handler=lambda inputs: CliResult(text=repr(sorted(inputs.items()))),
        parameters=parameters,
    )


def _contracts_server() -> BraveMcpServer:
    command = _command("contracts:get", CliParameter(name="contract_id", description="ID.", required=True))
    return BraveMcpServer(BraveMcpToolRegistry.from_entries([CliCatalogEntry("c", command)]))


@asynccontextmanager
async def _connected_client(server: BraveMcpServer) -> AsyncIterator[ClientSession]:
    """Connect a real MCP client to the server over in-memory streams."""
    protocol = server.build_server()
    async with create_client_server_memory_streams() as (client_streams, server_streams):
        serving = asyncio.create_task(protocol.run(*server_streams, protocol.create_initialization_options()))
        try:
            async with ClientSession(*client_streams) as session:
                await session.initialize()
                yield session
        finally:
            serving.cancel()


def test_registry_maps_colon_to_hyphen_and_skips_own_commands() -> None:
    """Tool names replace ':' with '-' and brave-mcp's own commands are not offered."""
    entries = [
        CliCatalogEntry("contracts", _command("contracts:get")),
        CliCatalogEntry("brave-mcp", _command("mcp:serve")),
    ]

    registry = BraveMcpToolRegistry.from_entries(entries)

    assert [tool.name for tool in registry.tools] == ["contracts-get"]
    assert registry.get("mcp-serve") is None


def test_registry_rejects_two_commands_with_one_tool_name() -> None:
    """Two commands that map to one tool name raise a ValueError that names both."""
    entries = [CliCatalogEntry("a", _command("contract:get")), CliCatalogEntry("b", _command("contract-get"))]

    with pytest.raises(ValueError, match="both map to MCP tool 'contract-get'"):
        BraveMcpToolRegistry.from_entries(entries)


def test_input_schema_marks_required_inputs_and_maps_choices_to_enum() -> None:
    """Required inputs appear in 'required' and choices become an enum."""
    command = _command(
        "report:run",
        CliParameter(name="contract_id", description="ID.", required=True),
        CliParameter(name="format", description="Format.", choices=("text", "json")),
    )
    tool = BraveMcpToolRegistry.from_entries([CliCatalogEntry("r", command)]).tools[0]

    schema = tool.input_schema()

    assert schema["required"] == ["contract_id"]
    assert schema["properties"]["format"] == {
        "type": "string",
        "description": "Format.",
        "enum": ["text", "json"],
    }


def test_to_inputs_converts_booleans_and_rejects_nested_values() -> None:
    """Booleans become 'true' or 'false'. A list is rejected with a fix line."""
    tool = BraveMcpToolRegistry.from_entries([CliCatalogEntry("x", _command("flag:set"))]).tools[0]

    assert tool.to_inputs({"force": True, "count": 3}) == {"force": "true", "count": "3"}
    with pytest.raises(ValueError, match="fix: pass a string, number, or boolean"):
        tool.to_inputs({"items": ["a"]})


def test_call_tool_returns_error_result_for_unknown_tool_and_invalid_input() -> None:
    """Unknown tools and invalid inputs return is_error results instead of raising."""
    command = _command("contracts:get", CliParameter(name="contract_id", description="ID.", required=True))
    server = BraveMcpServer(BraveMcpToolRegistry.from_entries([CliCatalogEntry("c", command)]))

    unknown = asyncio.run(server.call_tool("missing", {}))
    missing_input = asyncio.run(server.call_tool("contracts-get", {}))

    assert unknown.is_error is True
    assert "unknown tool 'missing'" in unknown.content[0].text
    assert missing_input.is_error is True
    assert "missing required input(s) for contracts:get: contract_id" in missing_input.content[0].text


def test_call_tool_returns_command_text_on_success() -> None:
    """A successful call returns the command text as text content."""
    command = _command("contracts:get", CliParameter(name="contract_id", description="ID.", required=True))
    server = BraveMcpServer(BraveMcpToolRegistry.from_entries([CliCatalogEntry("c", command)]))

    result = asyncio.run(server.call_tool("contracts-get", {"contract_id": "C-1"}))

    assert result.is_error is False
    assert result.content[0].text == "[('contract_id', 'C-1')]"


def test_protocol_handshake_reports_identity_and_lists_tools() -> None:
    """A real MCP client sees the server name, version, and the mapped tool with its schema."""

    async def scenario() -> tuple[object, object]:
        async with _connected_client(_contracts_server()) as session:
            return await session.initialize(), await session.list_tools()

    init, listed = asyncio.run(scenario())

    assert init.server_info.name == "brave-mcp"
    assert init.server_info.version == "0.1.0"
    assert [tool.name for tool in listed.tools] == ["contracts-get"]
    assert listed.tools[0].input_schema["required"] == ["contract_id"]


def test_protocol_error_result_keeps_connection_open_for_next_call() -> None:
    """An unknown tool returns is_error over the protocol, and the next call still succeeds."""

    async def scenario() -> tuple[object, object]:
        async with _connected_client(_contracts_server()) as session:
            unknown = await session.call_tool("missing", {})
            success = await session.call_tool("contracts-get", {"contract_id": "C-1"})
            return unknown, success

    unknown, success = asyncio.run(scenario())

    assert unknown.is_error is True
    assert "unknown tool 'missing'" in unknown.content[0].text
    assert success.is_error is False
    assert success.content[0].text == "[('contract_id', 'C-1')]"
