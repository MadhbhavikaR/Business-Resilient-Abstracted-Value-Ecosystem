# /copilot

Send one prompt to the GitHub Copilot CLI from the BRAVE TUI command center.

## Inputs

| Name | Type | Default | Required |
|------|------|---------|----------|
| prompt | text after the command | none | yes |

## Usage

Type this in the command center:

```text
/copilot Summarise the README
```

## Prerequisite

Sign in to the Copilot CLI first. See [Sign in](README.md#sign-in).

## Results

| Case | Result |
|------|--------|
| Copilot finishes | Your prompt shows as a user line. The answer shows below it. |
| Copilot fails or times out | The reason shows in the bottom panel. |
| `copilot` is not on PATH | The bottom panel shows `harness executable not found: copilot`. |
| No prompt given | The command returns `copilot: no prompt given. fix: run /copilot <prompt>.` |

## Model

Run `/harness:model`. One popup shows the model and the reasoning effort. Choose both. The choices are saved in `copilot-preferences.json` under `BRAVE_HOME` and apply to new TUI sessions. The model list and the reasoning levels are cached in `copilot-model-cache.json` for `model_cache_ttl_seconds` (default 3600). If the saved model or effort is no longer offered, BRAVE clears it and logs a warning.

## Mode

Run `/copilot:mode` to open the mode list. The modes are Agent, Plan, and Autopilot. Each entry shows its description. Choose one. The choice applies to the current TUI session only. It is not saved, so a new TUI session starts in the Copilot default mode.

Autopilot runs tools without permission popups. Choose it only when you accept that Copilot acts without asking.

## Auto prefix

Run `/copilot:activate` to turn the command center into a prompt box. The `/copilot ` prefix fills the box for you. Type your prompt and press Enter.

Run `/copilot:deactivate` to remove the prefix.

## Permissions and questions

- When Copilot wants to run a tool and no saved approval covers it, a popup opens. Choose `approve`, `deny`, or `approve_always`. Choose `approve_always` to save the approval. The popup has no note field.
- Cancel the popup to deny the tool.
- A tool that you approved with `approve_always` runs without a popup. BRAVE saves the approval in `approvals.json` under `BRAVE_HOME/agents`.
- Run `/copilot:reset-allowed-tools` to clear the Copilot approvals. Copilot asks again for each tool.
- When Copilot asks a question, a popup opens. It shows the question and the options as choices. An optional `Additional input` field lets you add text. Submit the popup or cancel it. A cancel sends `The user cancelled the question. Continue without an answer.`
- The question popup waits up to `popup_wait_seconds` (default 120 s, set in the `agents` settings section) for your answer. At the end of the wait the popup closes and the question fails.

## Notes

- The command returns at once. Copilot runs in the background. The TUI stays usable.
- Each run writes one block. Your prompt is a plain user line. The answer shows in its own colour.
- Thinking folds under your prompt. Press `ctrl+o` to expand it.
- The footer shows the model and the reasoning effort on its left side.
- A run stops after the prompt run limit (300 s) and shows a timeout message.
- A stop returns at once. The Copilot process keeps running. The next prompt waits up to `stop_wait_seconds` (default 10 s, set in the `agents` settings section) for the stopped reply to end, then uses the same session. If the reply does not end in time, the process restarts with a handoff file. The next prompt starts a new session with that file.
