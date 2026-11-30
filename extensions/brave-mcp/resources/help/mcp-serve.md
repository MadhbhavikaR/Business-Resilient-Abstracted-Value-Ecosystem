# mcp:serve

Start an MCP server over stdio. The server offers every headless command of the started extensions as a tool.

## Usage

```bash
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:serve
```

Load every extension whose commands the agent must call. Pass each one with `--extension`.

## Inputs

None.

## Behaviour

1. Read the command catalog from the `cli.catalog` service.
2. Offer one tool for each command. The tool name replaces `:` with `-`.
3. Run a tool call as the matching headless command. The result returns as tool output.
4. Stop when the client closes stdin.

The server writes only protocol messages to stdout. Log lines go to stderr.

## Client configuration

Add the server to an MCP client. Run the client from the repository root, so the `./extensions/...` paths resolve.
Set the master key in the client environment. An MCP client starts the server without a terminal, so the `auto` key mode fails. Use `env` mode with a key that you store in the client's secret store. Do not write the key into a shared file.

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

## Known limitation

The server stops when stdin closes. A client must keep stdin open until it reads every reply. A client that sends requests and then closes stdin can lose the replies.
## Security
Every tool runs with the rights of the BRAVE process. The server exposes every command of the loaded extensions. Some commands read or change secrets and files.

Run `mcp:serve` only for clients you trust. Load only the extensions that the agent must use.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | The client closed stdin. The server stopped normally. |
| `1` | The server failed. See the error line on stderr. |
| `2` | Usage error. Two commands map to one tool name. Rename one command. |
