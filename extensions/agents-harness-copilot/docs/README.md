# agents-harness-copilot

This extension adds the GitHub Copilot CLI harness. It exports the `agents.invoke.copilot` capability. Workflow AI steps call this capability.

## Requirements

- The `copilot` executable must be on PATH. Run `copilot:check` to test this.
- The Copilot CLI needs a signed-in account. The auth extension owns sign-in.
- The `brave-agents-sdk` package must be installed. The harness add-on depends on it.

## Commands

| Command | Purpose |
|---------|---------|
| `copilot:check` | Check that the `copilot` executable is on PATH. |

See [resources/help/README.md](../resources/help/README.md) for the help index.

## Capability

`agents.invoke.copilot` takes the request keys listed in [api.md](api.md).

## Status

Live Copilot CLI protocol shapes are unverified. Unit tests use a fake executable.
