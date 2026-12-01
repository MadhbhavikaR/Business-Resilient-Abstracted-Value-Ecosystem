# brave-mcp API

This page describes the MCP server commands and the tool contract.

## Commands

| Command | Purpose |
|---|---|
| `mcp:tools` | Lists the tools available from the loaded extensions. |
| `mcp:serve` | Starts the MCP server over standard input and standard output. |

The `brave-mcp` commands are not exposed as tools.

## Tool names

Each headless command from the loaded extensions becomes an MCP tool. The server replaces colons in the command name with hyphens.

Example: `workflow:run` becomes `workflow-run`.

If two commands produce the same tool name, the server reports a conflict. Rename one command.

## Inputs and errors

Tools accept JSON strings, numbers, and booleans. They do not accept arrays or objects.

A tool call with missing or invalid input returns an MCP error result. The server stays running.

## Access

The server exposes every headless command from every loaded extension. See [Security](./security.md) before connecting a client.

## Related pages

- [Overview](./README.md)
- [Client setup](./client-setup.md)
- [Security](./security.md)
- [User help](../resources/help/README.md)
