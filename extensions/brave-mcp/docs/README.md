# brave-mcp

The `brave-mcp` extension exposes BRAVE headless commands as tools for MCP clients. Each tool runs the same command that a person can run through `brave exec`.

## Start here

- [Client setup](./client-setup.md): list tools, start the server, and configure an MCP client.
- [Security](./security.md): understand which commands a connected client can run.
- [User help](../resources/help/README.md): server commands and tool listing.

## Tool names and inputs

The server changes each command name from `group:action` to `group-action`. For example, `workflow:run` becomes `workflow-run`.

Tools accept string, number, and boolean inputs. They do not accept lists or objects. A failed tool call returns an error result. The server remains available for later calls.

If two commands produce the same tool name, the server reports the conflict and stops the setup. Rename one of the commands to make the tool names unique.

## Server behavior

The server uses standard input and standard output for MCP messages. Keep both streams available until the client receives its replies.

## Related documentation

- [CLI command catalog](../../../docs/architecture/brave-core-sdk-reference.md#command-catalog)
- [Core secret storage](../../../docs/architecture/core-secrets.md)
