# Copilot Harness Manual Index

Index of markdown help content for the agents-harness-copilot extension.

## Pages

- [copilot:check](copilot-check.md)

## Command line

Run this without the TUI.

```shell
brave exec --extension ./extensions/agents-harness-copilot copilot:check
```

| Command | Purpose |
|---------|---------|
| `copilot:check` | Check that the `copilot` executable is on PATH. |

This extension exports the `agents.invoke.copilot` capability. Workflows call it. The capability has no CLI form.

Note: The Copilot CLI needs a signed-in account. Sign-in belongs to the auth extension. This extension does not sign in.
