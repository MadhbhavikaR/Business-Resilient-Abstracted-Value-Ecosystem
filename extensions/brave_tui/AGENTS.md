# DOX: extensions/brave_tui

## Purpose
Owns the command center: the shell, the dashboard, the event bus for the TUI, and the master-key login screen.

## Ownership
- `src/brave_tui/tui_dashboard/`: header, footer, and workspace families. See its child contract.
- `src/brave_tui/tui_workflows/`: TUI workflow state. See its child contract.
- `src/brave_tui/tui_runtime_pkg/`: runtime, session controller, built-in commands, and workers.
- `src/brave_tui/tui_events/`, `tui_state/`, `tui_surfaces/`, `tui_notifications/`, `tui_models/`, `tui_interaction/`: domain packages.
- `src/brave_tui/services/`: runtime services.

## Local Contracts
- Keep the command center keyboard-first.
- Keep the shell chrome under the runtime. Extensions do not draw shell chrome.
- Keep the TUI event bus in-process. It is separate from the core bus.
- Put reusable widgets in `brave_tui_sdk/screen_components/`. Do not copy them into this extension.
- Keep `interactive_non_tty` set to `false` by default.
- Keep the package layout by domain. Do not add a new top-level package for one screen.
- Keep the master-key login UI and its services here. The `auth` extension does not own them.

## Work Guidance
- Run the TUI through `./bin/brave.sh` for a live check. Use [tui-screenshot](../../.github/skills/tui-screenshot/SKILL.md) when layout matters.

## Verification
- `uv run --system-certs pytest -q tests/extensions/brave_tui`
- `brave-core-sdk extension validate extensions/brave_tui`

## Child DOX Index
- [tui_dashboard](./src/brave_tui/tui_dashboard/AGENTS.md): header, footer, and workspace families.
- [tui_workflows](./src/brave_tui/tui_workflows/AGENTS.md): workflow state and session commands.
