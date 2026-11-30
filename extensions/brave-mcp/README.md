# brave-mcp

Serve BRAVE headless commands to MCP clients over stdio.

## Commands

Run these from the repository root:

```shell
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:tools
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:serve
```

- `mcp:tools` lists the tools that the server offers.
- `mcp:serve` starts the MCP server on stdin and stdout.

## MCP client setup

Run the client from the repository root. The client needs the master key in its environment, because it starts the server without a terminal. Use `env` key mode. Store the key in the client's secret store.

```json
{
  "mcpServers": {
    "brave": {
      "command": "uv",
      "args": [
        "run", "--system-certs", "brave", "exec",
        "--extension", "./extensions/brave-workflows",
        "--extension", "./extensions/brave-mcp",
        "mcp:serve"
      ],
      "env": {
        "BRAVE_MASTER_KEY": "<your master key>",
        "BRAVE_MASTER_KEY_MODE": "env"
      }
    }
  }
}
```

## Tools

Each headless command of the loaded extensions becomes one tool.
The tool name replaces `:` with `-`. For example, `workflow:run` becomes `workflow-run`.
The `brave-mcp` commands are not exposed as tools.

## Security

The server exposes every command of the loaded extensions. Any MCP client that connects can run them.
Load only the extensions that the agent must use. Run the server only for trusted clients.

## Core dependency

`brave-mcp` reads the command list from the `cli.catalog` service. See
[ADR-0025](../../docs/adr/adr-0025-expose-cli-catalog-as-core-service.md).

## Tests

```shell
uv run --system-certs --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests
```

## Layout

- `extension.yaml`: manifest. Requires the `cli.catalog` capability.
- `config.yaml`: default settings.
- `src/brave_mcp/`: extension code.
- `tests/`: pytest tests.
- `resources/help/`: help pages shown to users.
