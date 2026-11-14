# DOX: extensions/agents-harness-pi

## Purpose
Adds the pi RPC harness. It exports the `agents.invoke.pi` capability and the `pi:check` command. Workflow AI steps call the capability. This extension owns the pi RPC adapter and its entry point under `src/agents_harness_pi/`.

## Local Contracts
- Own only this folder: `src/agents_harness_pi/`, `tests/`, `docs/`, `resources/help/`, `extension.yaml`, `config.yaml`, and `pyproject.toml`.
- Import only `brave_agents_sdk` and this package. Do not import Textual.
- Do not import `brave_tui_sdk` or TUI internals. Do not import other extensions' internals, such as `auth`.
- Keep the adapter in `agents_harness_pi_pi_rpc_adapter.py`. Keep the entry point in `agents_harness_pi_extension.py`.
- Keep the capability name `agents.invoke.pi`. The base class `HarnessExtension` builds it from the harness name `pi`.
- Keep the capability list in `extension.yaml` equal to `agents.invoke.pi`. Do not add unknown fields to `extension.yaml`.
- The `pi:check` command comes from the `HarnessExtension` base class. Do not declare it in `extension.yaml`.
- Keep the pi argv in `build_argv`. Keep `--mode rpc`, `--no-session`, and `--no-extensions` in every run.
- Keep the run in RPC mode. Send one `prompt` command. End the run only at the `agent_settled` record.
- Keep `capabilities` equal to streaming and cancel. Keep the `abort` message for cancel.
- The adapter does not read `options`. Do not add an option without a reader and a doc entry.
- Keep `config.yaml` with empty `exact` and `regex` maps. Add a setting only with a matching description and a reader in code.
- Name every file with the prefix `agents_harness_pi_` when you add a module under `src/`.
- Put one class in one Python module. Do not add a second class to an existing module.
- Keep the RPC mapping in `map_record` and `terminal_outcome`. Fail a rejected `prompt` response. Complete only at `agent_settled`.
- Keep the `docs/api.md` Status section true. State that the pi RPC protocol is unverified while no live trace confirms it.
- Keep `resources/help/README.md`, `resources/help/pi-check.md`, and `docs/` in sync with behaviour. Update them in the same change.
- Raise an explicit error for invalid input. Do not fall back silently.

## Child DOX Index
[]

## Verification
- `uv run --system-certs pytest -q extensions/agents-harness-pi/tests`
- `brave-core-sdk extension validate extensions/agents-harness-pi`
