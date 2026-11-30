# brave-harness-copilot API

## Service

| Name | Type | Provided by |
|------|------|-------------|
| `agents.invoke.copilot` | `HarnessService` | this extension |

`HarnessService.invoke` takes these keys:

| Key | Type | Required | Default | Meaning |
|-----|------|----------|---------|---------|
| `prompt` | str | yes | none | Full prompt text. |
| `timeout_seconds` | float | yes | none | Wall-clock limit. |
| `model` | str or None | no | None | Model name. None uses the Copilot default. |
| `working_directory` | str or None | no | None | Directory the run uses. |
| `options` | dict or None | no | None | Harness options. `allow_all_tools: true` approves every tool permission. Without it, each tool permission goes to `on_question` as an approve or deny choice. A run with no `on_question` denies every tool permission. |
| `on_event` | callable or None | no | None | Receives `{"kind": str, "text": str}` per event. Kinds: `text_delta`, `thinking`, `tool`. |
| `cancel_signal` | object or None | no | None | Stops the run when `is_cancelled()` returns True. The adapter sends `session/cancel`. |
| `on_question` | callable or None | no | None | Receives `{"kind": "permission", "text": str, "choices": [str]}` for a tool permission. The text names the tool, the command, and the file. The choices are `approve`, `deny`, and `approve_always` when Copilot offers an always option. Return one of them. Receives `{"kind": "question", "text": str, "choices": [str]}` for a question. Return the answer text. |
| `mcp_servers` | list or None | no | None | MCP servers for the run. Each entry has `name`, `command`, optional `args`, `env`, and `secret_refs`. The list goes to ACP `session/new` as `mcpServers`, in stdio form. `env` becomes `[{"name", "value"}]`. A changed list starts a new session. A changed `working_directory` also starts a new session. |

The adapter also has `list_models()` and `set_model(model)`. `list_models` returns the model cards from the cache while it is fresh. Otherwise it reads the ACP session and saves the list to `copilot-model-cache.json` in `BRAVE_HOME`. `set_model` applies one id to the session. An unknown id raises `HarnessError`.

It returns a dict with these keys:

| Key | Type | Meaning |
|-----|------|---------|
| `status` | str | `completed`, `failed`, `cancelled`, or `timed_out`. |
| `text` | str | Final answer. Empty when the run did not complete. |
| `error_message` | str | Reason for a non-completed status. Empty otherwise. |

## Session

- The adapter starts `copilot --acp` once. It keeps one ACP session for its life, so the model keeps the memory of earlier prompts.
- A new `working_directory` starts a new session. The stored model is applied to it again.
- A stop or timeout sends `session/cancel` and returns at once. The process keeps running, and no kill is sent.
- The next prompt waits up to `stop_wait_seconds` (default 10 s, set in the `agents` settings section) for the stopped prompt to end. When it does not end in time, the adapter writes a handoff file to `$BRAVE_HOME/handoffs/`, ends the Copilot process, and runs the next prompt in a new session that starts with the handoff. Handoff files older than `handoff_retention_days` (default 30, set in the `agents` settings section) are deleted.
- When it ends, the next prompt reuses the session.
- A late answer or permission after a stop is dropped or rejected.

## Questions

- The adapter adds an instruction to each prompt. Every question the model asks, including yes/no and "should I" questions, must use one fenced `brave-question` block that holds JSON: `{"id": "...", "question": "...", "choices": [...]}`. `choices` is optional. A question in plain text does not open a popup.
- The adapter shows the question through `on_question` as a `QUESTION` event with `choices`. The popup shows the choices as clickable options and an optional note field. The answer goes back as `Answer to question <id>: <answer>`.
- The question popup waits up to `popup_wait_seconds` (default 120 s) for your answer. A countdown shows the time left, and turns red in the last 30 seconds. The popup then closes and the question fails. A permission popup that times out is denied.
- A malformed block fails the prompt. More than 5 questions in one prompt fail the prompt. A question with no answer channel fails the prompt.

## Modes

- `set_mode(mode_id)` sends `session/set_mode` to the ACP session. The valid ids are the modes that Copilot lists in its `session/new` response.
- An unknown id raises `HarnessError` before any request. The message lists the valid ids.
- The chosen mode lasts for this adapter only. A new TUI session starts in the Copilot default mode. The mode is not saved to `copilot-preferences.json`.
- `/copilot:mode` in the TUI opens the mode list.
- `approve_always` saves the tool title in `BRAVE_HOME/agents/approvals.json` under the `copilot` key. The file has this shape: `{"approvals": {"<harness>": ["<tool title>"]}}`. A saved title runs without a popup. A corrupt file raises `HarnessError` with a fix line. It does not allow the tool.
- `/copilot:reset-allowed-tools` removes only the `copilot` key from that file. Other harness keys stay.

## Output

- The bottom panel shows the user line, the answer, the thinking, and the tool calls as separate parts.
- Thinking and tool calls fold. Both start collapsed. Press ctrl+o to expand them.

## Commands

| Command | Inputs | Output |
|---------|--------|--------|
| `copilot:check` | none | Exit 0 with the path, or exit 1 with a `fix:` line. |

## Errors

| Case | Result |
|------|--------|
| `copilot` not on PATH | `invoke` raises `HarnessUnavailableError`. It does not return a status. |
| Run exceeds `timeout_seconds` | `status` is `timed_out`. The adapter sends `session/cancel`. |
| Cancel signal set | `status` is `cancelled`. The adapter sends `session/cancel`. |
| Protocol error or process exit during a run | `status` is `failed`. `error_message` holds the reason. |
| Unknown model in `set_model` | `HarnessError` with the list of valid ids. |

## Tests

Tests use a fake Copilot process. They do not start the real `copilot` binary.
