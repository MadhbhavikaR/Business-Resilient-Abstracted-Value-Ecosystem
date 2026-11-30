"""Map catalog commands to MCP tool names."""

from __future__ import annotations

from collections.abc import Iterable

from brave_core_sdk import CliCatalogEntry

from brave_mcp.brave_mcp_tool import BraveMcpTool

OWN_EXTENSION_NAME = "brave-mcp"


class BraveMcpToolRegistry:
    """Hold one MCP tool for each catalog command except this extension's own.

    Args:
        tools: The tools to offer.

    """

    def __init__(self, tools: tuple[BraveMcpTool, ...]) -> None:
        """Index the tools by name."""
        self._tools: dict[str, BraveMcpTool] = {tool.name: tool for tool in tools}

    @property
    def tools(self) -> tuple[BraveMcpTool, ...]:
        """Return the tools in catalog order."""
        return tuple(self._tools.values())

    def get(self, name: str) -> BraveMcpTool | None:
        """Return the tool with ``name``, or ``None`` when no tool has that name."""
        return self._tools.get(name)

    @classmethod
    def from_entries(cls, entries: Iterable[CliCatalogEntry]) -> BraveMcpToolRegistry:
        """Build the registry from catalog entries.

        Raises:
            ValueError: When two commands map to one tool name.
        """
        tools: dict[str, BraveMcpTool] = {}
        for entry in entries:
            if entry.extension_name == OWN_EXTENSION_NAME:
                continue
            name = entry.command.name.replace(":", "-")
            existing = tools.get(name)
            if existing is not None:
                raise ValueError(
                    f"commands {existing.command.name!r} and {entry.command.name!r} "
                    f"both map to MCP tool {name!r}. "
                    f"fix: rename one command so it differs after ':' becomes '-'"
                )
            tools[name] = BraveMcpTool(name=name, command=entry.command, extension_name=entry.extension_name)
        return cls(tuple(tools.values()))
