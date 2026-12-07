# DOX: extensions/brave-harness-copilot

## Purpose
Adds the GitHub Copilot CLI harness. It exports the `agents.invoke.copilot` capability, the `copilot:check` command, and the `/copilot` TUI command. Workflow AI steps call the capability. This extension owns the Copilot adapter and its entry point under `src/brave_harness_copilot/`.

## Local Contracts
- Own only this folder: `src/brave_harness_copilot/`, `tests/`, `docs/`, `resources/help/`, `extension.yaml`, `config.yaml`, and `pyproject.toml`.
- Import only `brave_agents_sdk` and this package. Do not import Textual.
- Do not import `brave_tui_sdk` or TUI internals. Do not import other extensions' internals, such as `brave_auth`.
- Keep the adapter in `brave_harness_copilot_acp_adapter.py`. Keep the JSON-RPC client in `brave_harness_copilot_acp_client.py`. Keep the entry point in `brave_harness_copilot_extension.py`.
- Run Copilot only through `copilot --acp`. The adapter speaks ACP (JSON-RPC over stdio). Do not add a `-p` or argv-per-prompt path.
- Keep one `copilot --acp` process and one ACP session for each adapter instance. The adapter lives for one TUI session, so memory carries across prompts. A new working directory starts a new session. Stop the process and join its reader thread from `on_stop`.
- Keep the capability name `agents.invoke.copilot`. The base class `HarnessExtension` builds it from the harness name `copilot`.
- Keep the capability list in `extension.yaml` equal to `agents.invoke.copilot`. Do not add unknown fields to `extension.yaml`.
- The `copilot:check` command and the `/copilot` TUI command come from the SDK base classes (`HarnessExtension` and `HarnessAskController`). Do not declare them in `extension.yaml` or add a second controller.
- `extension.yaml` declares `brave_tui` as a dependency. The engine then starts this harness after `tui.sdk` exists. Without a TUI, `HarnessAskController` skips the `/copilot` commands and returns False.
- Sign-in belongs to the Copilot CLI.
- The user runs `copilot login`, or sets `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, or `GITHUB_TOKEN`.
- The harness does not read the `brave_auth` service.
- The harness does not add an auth provider setting.
- The SDK resolves secret references in `mcp_servers` before the harness runs.
- The harness receives plain values.
- Keep `capabilities` equal to `streaming`, `cancel`, and `tool_calls`. Keep `cancel` true only while the adapter sends `session/cancel` and ends a process that does not answer.
- Keep `session/request_permission` mapped to `on_question` as a permission with choices `approve`, `deny`, and `approve_always` (the last only when Copilot offers `allow_always`). Deny when there is no answer channel, when the answer fails, or when the run has no `allow_all_tools` option. A saved approval in the SDK `HarnessApprovalStore` allows without a popup.
- Do not expect `ask_user` in ACP mode. The `ask_user` tool and `elicitation/create` do not fire.
- Questions use a JSON protocol. Each prompt starts with an instruction that covers every question, including yes/no questions. The model replies with one `brave-question` fenced JSON block. The adapter parses it, calls `on_question` as a `QUESTION` event, and sends `Answer to question <id>: <answer>` back. Keep the instruction in `brave_harness_copilot_question_protocol.py`.
- The model follows the JSON instruction only through the prompt text. A malformed block fails the prompt.
- Tests use a fake Copilot process.
- Commands: `/copilot <prompt>`, `/harness:model` (model cards and reasoning effort in one popup; both saved to `copilot-preferences.json` in `BRAVE_HOME`), `/copilot:mode` (Agent, Plan, Autopilot from the ACP `session/set_mode`; applies to the TUI session only, never saved), `/copilot:reset-allowed-tools` (clears the `copilot` key of `approvals.json` in `BRAVE_HOME/agents`), `/copilot:activate` and `/copilot:deactivate` (auto prefix in the command box). The command center prompt never uses a reserved word.
- Each run writes one bottom-panel block. The user prompt is a plain user line. Thinking and tool activity go to separate accordions that start collapsed. `ctrl+o` expands them. The answer follows in its own colour. Do not call `show_text` for run output.
- The footer left slot shows `copilot: <model>, effort <effort>`. It reads the saved preferences at startup, without starting a session. A saved model or effort that the cached list does not offer is shown as empty.
- `/harness:model` reads the model list and the reasoning levels from `copilot-model-cache.json` in `BRAVE_HOME` while they are fresh (`agents.model_cache_ttl_seconds`, default 3600 s). It starts Copilot only on a cache miss, then saves the result.
- Question popups show the options as clickable choices, with an optional `note` field. The popup has no note on permission requests.
- Timers: `session/prompt` runs for `timeout_seconds` (300 s) per round. This run clock keeps running while a popup is open. A question or permission popup waits `popup_wait_seconds` (default 120 s, set in the `agents` settings section). On timeout the popup closes: a question fails, and a permission is denied. The stop wait uses `stop_wait_seconds`.
- Permission popups send `choices` `approve`, `deny`, and `approve_always` (`approve_always` only when Copilot offers `allow_always`). Choosing `approve_always` saves the tool title with `HarnessApprovalStore`. The TUI renders a dropdown only when `choices` is set.
- Stop policy: a stop or timeout sends `session/cancel` and returns at once. The process keeps running.
- The next prompt waits up to `stop_wait_seconds` (default 10 s, set in the `agents` settings section) for the stopped prompt to end. When it ends, the prompt runs in the same session.
- When the stopped prompt does not end in time, the adapter writes a handoff file to `$BRAVE_HOME/handoffs/`, ends the process, and runs the next prompt in a new session. The handoff holds the completed turns, the interrupted prompt, and the partial answer. The new session receives it before the new prompt.
- Handoff files older than `handoff_retention_days` (default 30, set in the `agents` settings section) are deleted when a new handoff is written.
- A late answer or permission request after a stop is dropped or rejected.
- Keep the model state in the adapter. Validate `set_model` against the model list from `session/new`.
- Keep the ACP mapping in `_on_notification`, `_on_server_request`, and `_decide_permission`. Update the fake-process tests in `tests/` after a change to these shapes.
- Keep `config.yaml` with empty `exact` and `regex` maps. Add a setting only with a matching description and a reader in code.
- Name every file with the prefix `brave_harness_copilot_` when you add a module under `src/`.
- Put one class in one Python module. Do not add a second class to an existing module.
- Keep `resources/help/README.md`, `resources/help/brave-harness-copilot-check.md`, `resources/help/brave-harness-copilot-ask.md`, and `docs/` in sync with behaviour. Update them in the same change.
- Raise an explicit error for invalid input. Do not fall back silently.

## Child DOX Index
[]

## Verification
- `uv run --system-certs pytest -q extensions/brave-harness-copilot/tests`
- `brave-core-sdk extension validate extensions/brave-harness-copilot`
