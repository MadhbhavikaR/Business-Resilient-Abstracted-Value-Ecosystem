# mcp:tools

List the MCP tools that `mcp:serve` offers.

## Usage

```bash
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp mcp:tools
brave exec --extension ./extensions/brave-workflows --extension ./extensions/brave-mcp --json mcp:tools
```

## Inputs

None.

## Output

One line for each tool. The line shows the tool name, the command name, and the summary.

With `--json`, the output is a JSON envelope with the fields `command`, `exit_code`, `text`, and `data`. The list is in `data.tools`. Each item has the fields `tool`, `command`, `extension`, and `summary`.

## Errors

The command fails when two commands map to one tool name. Rename one of the commands. Use a name that differs after `:` is replaced with `-`.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | The list printed. |
| `2` | Usage error. Two commands map to one tool name. Rename one command. |
