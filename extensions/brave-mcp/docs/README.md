# brave-mcp docs

The `brave-mcp` extension exposes BRAVE headless commands to MCP clients.
An MCP client calls a tool. The tool runs a BRAVE command through the same path as `brave exec`.

## How tools are named

Each tool name is the command name with `:` replaced by `-`.
For example, `contracts:get` becomes `contracts-get`.

The `brave-mcp` commands are not exposed as tools.

If two commands map to one tool name, `mcp:tools` and `mcp:serve` fail with exit code 2.
The error names both commands. Rename one command in its extension.

## Input rules

1. Pass each input as a JSON string, number, or boolean.
2. Pass booleans as JSON `true` or `false`. BRAVE receives `"true"` or `"false"`.
3. Do not pass lists or objects. The tool returns an error result.
4. Supply every required input. A missing input returns an error result that names it.

## Errors

A failed tool call returns an MCP error result (`isError: true`). The server keeps running.

## Commands

| Command | Purpose |
|---|---|
| `mcp:serve` | Start the MCP server on stdin and stdout. |
| `mcp:tools` | List the tools that `mcp:serve` offers. |

Run `brave exec mcp:tools` to check the tool list before you connect a client.

## Security

`mcp:serve` offers every loaded command to any connected MCP client.
This includes commands that read or change secrets, data, or workflow state.
Load only the extensions you trust. Connect only trusted clients.

## Known limitation

`mcp:serve` stops when stdin closes. A client that sends requests and then closes stdin can lose the replies. Keep stdin open until every reply arrives.
