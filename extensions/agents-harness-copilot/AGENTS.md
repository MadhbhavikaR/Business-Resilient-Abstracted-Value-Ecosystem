# DOX: extensions/agents-harness-copilot

## Purpose
Adds the GitHub Copilot CLI harness. It exports the `agents.invoke.copilot` capability and the `copilot:check` command. Workflow AI steps call the capability. This extension owns the Copilot adapter and its entry point under `src/agents_harness_copilot/`.

## Local Contracts
- Own only this folder: `src/agents_harness_copilot/`, `tests/`, `docs/`, `resources/help/`, `extension.yaml`, `config.yaml`, and `pyproject.toml`.
- Import only `brave_agents_sdk` and this package. Do not import Textual.
- Do not import `brave_tui_sdk` or TUI internals. Do not import other extensions' internals, such as `auth`.
- Keep the adapter in `agents_harness_copilot_copilot_cli_adapter.py`. Keep the entry point in `agents_harness_copilot_extension.py`.
- Keep the capability name `agents.invoke.copilot`. The base class `HarnessExtension` builds it from the harness name `copilot`.
- Keep the capability list in `extension.yaml` equal to `agents.invoke.copilot`. Do not add unknown fields to `extension.yaml`.
- The `copilot:check` command comes from the `HarnessExtension` base class. Do not declare it in `extension.yaml`.
- Keep the Copilot argv in `build_argv`. Keep `-p`, `--output-format json`, `-s`, and `--no-ask-user` in every run.
- Add `--allow-all-tools` only when `options.allow_all_tools` is `true`.
- Keep `capabilities` equal to streaming only. Do not claim `cancel`. Stop uses a process kill.
- Keep `config.yaml` with empty `exact` and `regex` maps. Add a setting only with a matching description and a reader in code.
- Name every file with the prefix `agents_harness_copilot_` when you add a module under `src/`.
- Put one class in one Python module. Do not add a second class to an existing module.
- Keep the Copilot protocol mapping in `map_record` and `final_text`. Mark any change to these shapes as unverified until a live run confirms it.
- Keep the `docs/api.md` Status section true. State that the Copilot protocol is unverified while no live run confirms it.
- Keep `resources/help/README.md`, `resources/help/copilot-check.md`, and `docs/` in sync with behaviour. Update them in the same change.
- Raise an explicit error for invalid input. Do not fall back silently.

## Child DOX Index
[]

## Verification
- `uv run --system-certs pytest -q extensions/agents-harness-copilot/tests`
- `brave-core-sdk extension validate extensions/agents-harness-copilot`
