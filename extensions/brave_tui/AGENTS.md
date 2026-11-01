# DOX: extensions/brave_tui

## Purpose
Textual-based BRAVE TUI runtime extension implementing shell layout, command registry, typed in-app event bus, and runtime kernel services.

## Ownership
Owned by this folder; all runtime and shell contracts for TUI live here.

## Local Contracts
- Keep extension semantics intact: `extension.yaml` entrypoint remains `tui_ext:TuiExtension`; defaults live in `config.yaml`.
- Package-by-domain structure is required and explicit:
  - `src/tui_shell/` for shell chrome, command lane, workspace widget, and layout helpers.
  - `src/tui_runtime_pkg/` for runtime orchestration, worker manager, reminders, and resume screen.
  - `src/tui_events/` for event envelope and in-process event bus contracts.
  - `src/tui_state/` for persistence/artifact/state models and repository contracts.
  - `src/tui_notifications/` for notification store and center model.
  - `src/tui_breadcrumbs/` for the shared breadcrumb trail widget.
  - `src/tui_surfaces/` for surface descriptors and lifecycle management.
  - `src/tui_models/` for shared TUI domain model contracts.
  - `src/tui_workflows/` for workflow models and workflow runtime execution engine.
  - `src/tui_components/` for shared UI components (`tables.py`, `feedback.py`, `navigation.py`, and reusable widgets).
  - `resources/help/` for manuals.
  - `src/tui_dashboard/` for authoritative shell BSML/TCSS assets.
  - `src/tui_dashboard/` now keeps one BSML and one TCSS asset per workspace subscreen (logs, notifications, extensions, login, help, settings, input-form), while shared tokens stay in `activity_screens.bsml`.
- Root modules in this directory are limited to manifest/config and non-code assets.
- Duplicate mirrors of package modules at root are forbidden.
- One class per Python file.
- Global shell chrome (header/footer/command lane) is runtime-owned; extension surfaces render inside workspace boundaries.
- Domain-specific rendering/forms belong to owning domain extensions, while TUI exposes generic workspace rendering primitives.
- When a domain extension owns a popup/form contract, keep layout literals in that extension’s `src/<screen_family>/` BSML/TCSS assets and consume them from the owning extension code. Avoid duplicating domain UI literals in TUI shell modules.
- Workspace modal screens must keep the modal root as the workspace-clipped container and render bordered page content inside an inner pane widget with explicit overflow scrollbars.

## Work Guidance
- Keep command center keyboard-first.
- Keep event bus in-process and isolated from BRAVE core output bus.
- Use `interactive_non_tty: false` default to prevent non-interactive test hangs.

## Verification
- `./bin/brave.sh` launches the foundational TUI stack in an interactive terminal.
- `uv run --system-certs pytest -q` and `uv run --system-certs ruff check src tests extensions` pass.

## Child DOX Index
- `src/tui_shell/` — shell widgets, command lane, and workspace presentation.
- `src/tui_runtime_pkg/` — runtime orchestration and worker/reminder/resume support.
- `src/tui_events/` — typed in-app event bus and envelope models.
- `src/tui_state/` — persistence/artifact and persisted workflow contracts.
- `src/tui_notifications/` — notification store and center view models.
- `src/tui_breadcrumbs/` — shared breadcrumb trail widget.
- `src/tui_surfaces/` — surface descriptors and mount/focus lifecycle contracts.
- `src/tui_models/` — shared runtime model contracts.
- `src/tui_components/` — reusable component abstractions.
- `src/tui_workflows/` — workflow models and workflow runtime.
- `resources/` — help assets only.

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
