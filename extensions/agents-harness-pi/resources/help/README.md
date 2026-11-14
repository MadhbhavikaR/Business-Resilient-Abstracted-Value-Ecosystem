# pi Harness Manual Index

Index of markdown help content for the agents-harness-pi extension.

## Pages

- [pi:check](pi-check.md)

## Command line

Run this without the TUI.

```shell
brave exec --extension ./extensions/agents-harness-pi pi:check
```

| Command | Purpose |
|---------|---------|
| `pi:check` | Check that the `pi` executable is on PATH. |

This extension exports the `agents.invoke.pi` capability. Workflows call it. The capability has no CLI form.

Note: The pi binary is an external program. Install it with the install step from the pi project. The installer does not install it for you.
