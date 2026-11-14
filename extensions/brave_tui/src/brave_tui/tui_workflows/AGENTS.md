# DOX: extensions/brave_tui/src/brave_tui/tui_workflows

## Purpose
Holds the TUI side of workflow runs: run state, step definitions, and capability requests.

## Local Contracts
- Save workflow state per session under the `tui.workflow` key.
- Do not add workflow resume. It was removed on purpose.
- Register `/session:cancel` and `/session:retry` only in `tui_runtime_pkg/brave_tui_tui_builtin_command_registrar.py`. Do not add a second registration.
- Keep the capability request and result types here. Do not copy them into `workflows`.
- Do not import Textual. Use the TUI SDK.

## Verification
- `uv run --system-certs pytest -q tests/extensions/brave_tui/workflows`
