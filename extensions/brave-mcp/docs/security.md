# MCP server security

This page explains which BRAVE commands an MCP client can run and how to protect the server.

## Commands exposed to clients

The server exposes every headless command from every extension loaded for that process. Any connected MCP client can call those tools.

This includes commands that read or change secrets, data, files, and workflow state. Load only extensions whose commands the client needs. Connect only trusted MCP clients.

## Protect the master key

The server starts without an interactive terminal. Configure `BRAVE_MASTER_KEY` and set `BRAVE_MASTER_KEY_MODE=env` in the client process environment.

Use the MCP client's secret-management feature to provide the key. Do not store the key in a committed file.

## Keep standard output clear

The MCP server uses standard input and standard output for protocol messages. Do not send diagnostic text to standard output.

## Related pages

- [Client setup](./client-setup.md)
- [MCP overview](./README.md)
- [Core secret storage](../../../docs/architecture/core-secrets.md)
