# brave-harness-copilot

This extension adds the GitHub Copilot CLI harness. It exports the `agents.invoke.copilot` capability. Workflow AI steps call this capability.

## Requirements

- The `copilot` executable must be on PATH. Run `copilot:check` to test this.
- The Copilot CLI needs a signed-in account. Sign in with `copilot login`, or set `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, or `GITHUB_TOKEN`. The brave-auth extension does not sign in to Copilot.
- This extension depends on the `brave-agents-sdk` package.

## Commands

| Command | Purpose |
|---------|---------|
| `copilot:check` | Check that the `copilot` executable is on PATH. |
| `/copilot <prompt>` | In the BRAVE TUI, send one prompt to Copilot. The answer shows in the bottom panel. See [resources/help/brave-harness-copilot-ask.md](../resources/help/brave-harness-copilot-ask.md). |
| `/harness:model` | In the BRAVE TUI, open a popup that lists the models and reasoning efforts. The choice applies to the next prompts and is saved for new TUI sessions. |
| `/copilot:mode` | In the BRAVE TUI, open a popup that lists the Agent, Plan, and Autopilot modes. The choice applies to the current TUI session only. |

See [resources/help/README.md](../resources/help/README.md) for the help index.

## Capability

`agents.invoke.copilot` takes the request keys listed in [api.md](api.md).

## Tests

Tests use a fake Copilot process. They do not start the real `copilot` binary.
