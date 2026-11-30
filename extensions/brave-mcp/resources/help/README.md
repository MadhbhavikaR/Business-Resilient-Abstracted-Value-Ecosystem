# brave-mcp

Expose headless BRAVE commands to MCP clients over stdio.

## Manuals

- [Overview](../../README.md): what this extension does and how to develop it.
- [mcp:serve](./mcp-serve.md): start the MCP server.
- [mcp:tools](./mcp-tools.md): list the tools that the server offers.

## Usage

List the tools from a terminal:

```shell
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:tools
```

Start the server for an MCP client:

```shell
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:serve
```


