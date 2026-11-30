# Terminal Extension Manual Index

Index of markdown help content for the terminal extension.

## Pages

- [Terminal Manual](terminal.md)

## Command line

Run this without the TUI. Add `--json` for a machine-readable envelope.

```shell
brave exec --extension ./extensions/brave_tui --extension ./extensions/brave-terminal terminal:run "<command>" [--timeout SECONDS]
```

| Command | Purpose |
|---------|---------|
| `terminal:run <command>` | Run one shell command. Print its output and exit code. |

`--timeout` defaults to 60 seconds. A timeout exits with code 124.
This extension requires `brave_tui` to be loaded in the same run.
