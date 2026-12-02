# Connect an MCP client to BRAVE

This guide shows how to start the BRAVE MCP server and configure a client to use it.

## Check the available tools

Load the extensions whose commands the client needs. Then list the tools:

```bash
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:tools
```

Each registered BRAVE command becomes one MCP tool. The tool name replaces `:` with `-`. For example, `workflow:run` becomes `workflow-run`.

The `brave-mcp` commands are not exposed as tools.

## Start the server

Run:

```bash
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:serve
```

The server uses standard input and standard output for MCP messages. Do not write logs or other text to those streams.

## Client configuration

Configure the client to run the server from the repository root. The server starts without a terminal, so provide the BRAVE master key through the client process environment.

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

Use your MCP client's secret-management feature for the master key. Do not commit the key to a configuration file.

## Input rules

MCP tools accept string, number, and boolean inputs. Do not pass lists or objects. Supply every required command input. The server returns an error result when an input is invalid.

## Related pages

- [MCP overview](./README.md)
- [Security guidance](./security.md)
- [Help manual](../resources/help/README.md)
