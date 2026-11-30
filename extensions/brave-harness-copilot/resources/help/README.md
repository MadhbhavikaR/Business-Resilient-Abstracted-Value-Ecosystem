# Copilot Harness Manual Index

Index of markdown help content for the brave-harness-copilot extension.

## Pages

- [copilot:check](brave-harness-copilot-check.md)
- [/copilot](brave-harness-copilot-ask.md)

## Sign in

Run `copilot login` in a terminal. The Copilot CLI stores its own login. You can also set `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, or `GITHUB_TOKEN`. BRAVE does not sign in to Copilot.

## Command line

Run this without the TUI.

```shell
brave exec --extension ./extensions/brave-harness-copilot copilot:check
```

| Command | Purpose |
|---------|---------|
| `copilot:check` | Check that the `copilot` executable is on PATH. |

## TUI

Type `/copilot <prompt>` in the command center. It needs the BRAVE TUI running. See [brave-harness-copilot-ask.md](brave-harness-copilot-ask.md).

| Command | Purpose |
|---------|---------|
| `/copilot` | Send one prompt to Copilot. The answer shows in the bottom panel. |
| `/harness:model` | Open one popup with the model and the reasoning effort. Both choices apply to the current TUI session and are saved for new sessions. |
| `/copilot:mode` | Open a popup with the Agent, Plan, and Autopilot modes. The choice applies to the current TUI session only and is not saved. |

This extension exports the `agents.invoke.copilot` capability. Workflows call it. The capability has no CLI form.

Note: The Copilot CLI needs a signed-in account. Sign in with `copilot login`. See [Sign in](#sign-in).
