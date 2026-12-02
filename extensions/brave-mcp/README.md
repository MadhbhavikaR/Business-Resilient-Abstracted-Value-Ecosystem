# brave-mcp

The `brave-mcp` extension makes headless BRAVE commands available to MCP clients. The server uses standard input and standard output to exchange messages with the client.

## Documentation

- [Developer overview](./docs/README.md)
- [API reference](./docs/api.md)
- [Client setup](./docs/client-setup.md)
- [Security](./docs/security.md)
- [User help](./resources/help/README.md)

## Commands

Run these from the repository root:

```shell
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:tools
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:serve
```

- `mcp:tools` lists the tools that the server offers.
- `mcp:serve` starts the MCP server.

## Client setup

The client starts the server without a terminal. Provide the BRAVE master key through the client's environment and store it with the client's secret-management feature.

See [Client setup](./docs/client-setup.md) for a complete configuration example.

## Security

The server exposes every command from every extension loaded for that process. Load only extensions the client needs, and connect only trusted clients. Read the [security guide](./docs/security.md) before enabling a client.

## Core dependency

The extension reads the command list from the `cli.catalog` service. See [ADR-0025](../../docs/adr/adr-0025-expose-cli-catalog-as-core-service.md).

## Tests

```shell
uv run --system-certs --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests
```
