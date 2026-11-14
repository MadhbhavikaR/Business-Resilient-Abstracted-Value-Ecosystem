# agents-harness-pi

This extension adds the pi RPC harness. It exports the `agents.invoke.pi` capability. Workflow AI steps call this capability.

## Requirements

- The `pi` executable must be on PATH. Run `pi:check` to test this.
- The `brave-agents-sdk` package must be installed. The harness add-on depends on it.

## Commands

| Command | Purpose |
|---------|---------|
| `pi:check` | Check that the `pi` executable is on PATH. |

See [resources/help/README.md](../resources/help/README.md) for the help index.

## Capability

`agents.invoke.pi` takes the request keys listed in [api.md](api.md).

## Status

Live pi RPC protocol shapes are unverified. Unit tests use a fake executable.
