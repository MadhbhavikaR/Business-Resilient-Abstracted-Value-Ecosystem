# TUI Runtime

The TUI runtime is a BRAVE extension under `extensions/brave_tui` that provides the interactive shell, workflow orchestration UI, and extension surface hosting while preserving core BRAVE contracts.

## Purpose

Provide a stable, keyboard-first shell/runtime for multi-extension workflows while keeping BRAVE core and engine contracts intact.

### Architecture at a glance (human view)

Think of BRAVE TUI as a shared operating frame for extension-driven work:

- Core framework (`src/brave`) supplies the platform primitives: config, extension loading, workflow runtime, secrets, and bus contracts.
- CLI remains the first control plane: extensions are discovered, loaded, and orchestrated through extension contracts before any UI concerns.
- TUI is a hybrid shell layer: it hosts shared chrome, commands, and workflow interactions while allowing each extension to expose its own workspace UI through the TUI SDK.
- Workflows tie multiple extensions together: commands invoke capability providers, workflow steps coordinate request/reply and state transitions, and each extension can contribute UI for its part of the journey.
- DSL support lives at the framework/workflow layer and is surfaced by runtime orchestration, not hardcoded per-screen logic.

In short: core provides the rules, CLI and extension contracts provide control, and TUI provides a human-friendly execution surface over the same system contracts.

## Ownership

- Runtime shell, orchestration UX, and global chrome are owned by the TUI runtime.
- Domain capability logic and domain-specific form/render projection remain owned by the implementing extensions.

## Components

| Package/module | Class / function | Responsibility |
| --- | --- | --- |
| `tui_ext.py` | `TuiExtension` | Extension entrypoint; stores extension config and builds runtime lazily |
| `tui_shell/tui_app.py` | `TuiApp` | Textual composition root with persistent shell layout and generic workspace render APIs |
| `src/tui_shell/` | shell widgets + command lane | Global chrome: header/workspace/footer, with command center rendered inside workspace |
| `src/brave_tui_sdk/` | `TuiExtensionSdk` + namespaces | Stable extension-facing runtime APIs |
| `src/tui_workflows/` | workflow models + `WorkflowRuntime` | Flat workflow state machine and step orchestration |
| `src/tui_events/` | `EventEnvelope`, `EventBus` | Typed envelope and in-process publish/subscribe bus |
| `src/tui_runtime_pkg/` | `TuiRuntime`, `TuiBuiltinCommandRegistrar`, `RuntimeWorkerManager`, `ReminderScheduler` | Runtime orchestration, built-in command registration wiring, worker lifecycle, reminders, and resume flow |
| `src/tui_state/` | persistence + artifacts + persisted workflow models | Resumable workflow state and transient artifact lifecycle |
| `src/tui_notifications/` | notification store + center model | Priority notifications, unread tracking, and center browsing model |
| `src/tui_surfaces/` | `SurfaceManager`, `SurfaceDescriptor` | Surface allocation, mounting, focus routing, and lifecycle ownership |
| `src/tui_models/` | shared model contracts | Cross-package runtime model contracts |
| `src/tui_breadcrumbs/` | `Breadcrumb` | Shared breadcrumb trail widget used by page screens |
| `resources/` | `resources/help/*` | Non-code manuals and user-facing help content |
| `src/*_screen/` | `<screen>.bsml` + `<screen>.tcss` + controller/model/cli modules | Authoritative extension-owned view/style contracts and screen family wiring |

## Foundational core features

Shared UI capabilities owned by the TUI runtime, available to every page/screen instead of being re-implemented per screen:

| Feature | Current location | Contract and status |
| --- | --- | --- |
| Breadcrumbs | `src/tui_breadcrumbs/` (`Breadcrumb`) + `brave_tui_sdk.BreadcrumbState` | Renders segments joined with `" > "`; supports direct `set_segments` and SDK-state binding (`bind_state` / `sync_from_state`) so payload-backed navigation state and UI trail remain aligned; styled via `src/tui_dashboard/tui_dashboard.tcss` |
| Scrolling / overflow | Textual `ScrollableContainer`, workspace JSON area (theme rules) | Long content scrolls vertically by wheel and keys instead of clipping; inner widgets keep their own ids/types for extension queries |
| Pagination | Shared `tui_models/pagination_state.py` + page screens (settings, notifications) | Centralized page-count and prev/next enabled state with standard footer text (`page i/n prev:<state> next:<state>`); N/P key navigation remains screen-owned where needed |
| Search / filtering | Command lane quick dropdown + help popup search input | Case-insensitive substring match over registered commands and manual titles, sorted results with inline descriptions; two independent implementations — share them when a third surface needs filtering |

## BSML ownership and runtime usage

- BSML files under each extension’s `src/<screen_family>/` are runtime inputs, not
  static placeholders.
- Domain extensions should own their own popup/form literals and consume BSML
  directly in extension code (for example, auth popup labels/placeholders).
- TUI shell should provide generic rendering surfaces and avoid hardcoding
  domain-specific UI literals that belong to another extension boundary.
- TUI-owned shell screens consume shared BSML contracts for user-facing literals.
  Notifications/logs and shell pages/popups use `src/tui_dashboard/activity_screens.bsml`
  as the source of truth for titles, hints, placeholders, and status messages.

## Boundary contracts

- TUI runtime location is `extensions/brave_tui`; no direct migration of TUI orchestration into `src/brave` core modules.
- BRAVE core bus remains unchanged and pull-based; TUI owns a separate typed in-app event bus for workflow and surface coordination.
- Workflow sequencing is runtime-owned; domain capabilities remain extension-owned.
- Surface placement/lifetime is runtime-owned; internal rendering is extension-owned.
- Header and global footer are TUI-owned; extensions can contribute only via structured status APIs.
- Header is framework-owned and not extension-mutable.
- Command center is workspace-scoped; extensions can only hide/show it through runtime SDK controls and cannot relocate it outside workspace.

## Configuration contracts

- Default runtime root: `~/.brave/tui`.
- Required subpaths: `config/`, `state/`, `runtime/`, `cache/`.
- Managed extension install root: `~/.brave/extensions/` with source-kind buckets `local/`, `git/`, and `zip/`.
- Override key: `extensions.tui.home_root`.
- Geometry defaults are framework-owned and fixed:
  - header rows: `2`
  - footer rows: `3`
  - command suggestion rows: `5`
  - Master-key session timing is configured through framework settings:
    - `general.master_login.timeout_minutes` (default `15`)
    - `general.master_login.warn_before_minutes` (default `2`)

## Behavioral contracts

- Command center supports normal mode and workflow-locked mode.
- `/login <provider>` is the provider-auth command surface; master-key unlock happens only through the login modal (not slash-command arguments).
- Master-key sessions are time-bounded: default timeout is 15 minutes with a warning popup before expiry; declining/canceling the warning re-locks TUI and re-prompts login.
- Command input has default focus at shell mount for keyboard-first usage.
- Typing `/` in the command lane opens a ranked quick-dropdown with inline command descriptions, fuzzy matching, and argument-aware suggestions.
- Command suggestions are rendered inline in the command lane (not the footer) with configurable visible entries (`command_suggestion_rows`, default `5`).
- Suggestion entries include global `?` help and command-specific `/<command>:?` manual aliases when a command publishes a man page.
- Up/Down keys move selection through the complete suggestion list; the visible rows window scrolls across all matches.
- `Tab` cycles forward through visible suggestions (wrapping through the full match list).
- `Enter` is two-phase when suggestions are open: first press accepts the selected suggestion into input, second press submits the command.
- `Esc` closes the command suggestion dropdown without clearing typed input.
- For `/extension:install local:...`, command suggestions switch to filesystem entries (directories and files) so local sources can be selected without typing full paths.
- For `/login`, command suggestions surface configured auth providers as argument completions.
- Mutable/actionable table screens use consistent keyboard affordances: `Enter` and `F2` both enter/activate cell-interaction mode (extensions/settings/notifications).
- Logs table remains explicitly read-only (search/sort/pagination/navigation only) and exposes no edit affordances.
- Schema-driven popup text fields support autocomplete when the field kind is `combo` (filtered option suggestions) or path-oriented (`path`, `file`, `directory`, `dir`, plus `filepath`/`folder` aliases); `Tab` accepts the highlighted suggestion, mouse click selects from the list, and `Enter` submits the form.
- BSML controls now include date/time surfaces (`date-picker`, `time-picker`, `calendar-picker`) so extensions can keep scheduling-style input contracts in markup instead of building ad-hoc Python prompts.
- Runtime contract for extension UI remains BSML + TCSS first: layout and styling in resource files, orchestration and domain behavior in Python.
- `F1` and `?` open searchable help popup documentation.
- `/<command>:?` opens command-specific manuals rendered from markdown.
- Built-in manuals and global help are loaded from `extensions/brave_tui/resources/help/*.md` with `README.md` as the index.
- Footer has three framework-owned lines:
  - line 1: dynamic key help with auto-projected tooltip text from active footer icons
  - line 2: extension/runtime status and progress messages
  - line 3: extension icon area (multiple icons), each requiring a tooltip
- Paginated tables auto-size page capacity to visible table height and only expose additional pages when filtered rows exceed the viewport capacity.
- Workflow-locked mode preserves safe controls (`/status`, `/tui:status`, `/logs`, `/tui:logs`, `/workflow:cancel`, `/retry`, `/workflow:resume`, `/workflow:resume:list`, `/workflow:discard`, `/notifications`, `/tui:notifications`).
- Extension settings edits are staged during an open settings popup; on popup close, a single reload decision runs only when dirty edits occurred (immediate reload/restart when idle, or deferred `/reload confirm` reminder after active work completes).
- Notification center operations do not mutate workflow persistence expiry policy.
- `/notifications` and `/tui:notifications` open a paginated notifications table sorted by descending epoch time and rendered in local time.
- Notification rows support persistent read/unread toggles and optional sender-declared slash-command actions.
- Extensions list table supports inline editing for editable cells (`Version`, `Description`, `Entry Point`) via `F2`, with edits constrained to the workspace modal surface.
- Workspace modal windows (settings, notifications, logs, help, login, auth/input popups, extensions page) must open within the workspace visual context and temporarily hide/block the command center; header, workspace, and footer stay visible.
- Workspace modal positioning is framework-owned: every framework screen and popup root is constrained to the workspace viewport, and shell visibility must not depend on transparent screen backgrounds.
- Workspace activity pages must use two containers: a workspace-clipped viewport root and an inner bordered pane with explicit overflow scrollbars. This rule applies to notifications, logs, and extensions list screens.
- Extension CSS is extension-owned: runtime auto-loads `.tcss` files from each extension's `resources/` folder.
- Extension CSS is workspace-scoped and conflict-guarded: selectors must target extension-specific ids/classes prefixed with the extension name (example: `#odcs-contracts-panel`, `.odcs-contracts-table`) and must not target shell chrome tokens (`header`, `footer`, `command-center`, `workspace`).
- Non-compliant extension stylesheets are skipped and surfaced as warning notifications/runtime logs; they are never silently accepted.
- Workspace remains visually empty until an extension explicitly renders content.
- Long-running work must run via non-blocking worker patterns; UI event loop cannot be blocked.
- Extension failures are converted into structured workflow/runtime errors without terminating the shell.
- `/extension:install` performs one-shot validate + managed copy/clone/extract + hot-load so a valid extension is available in the current TUI session without manual reload.
- `/extension:remove` removes matching managed install folders in addition to source registration, while preserving or purging config overrides based on mode.

## Relationship to existing BRAVE architecture

- Uses existing BRAVE extension discovery/loading lifecycle.
- Must not introduce direct extension-to-extension imports for orchestration; capabilities are coordinated via runtime request/reply over the TUI event bus.
- Uses BRAVE home/secrets ownership model; secret values must not leak into generic event payloads, logs, or persisted workflow state.


## P3 Reliability Hardening Slices

These slices are intentionally small so behavior changes stay easy to validate and rollback if needed.

| Slice | Scope boundary | Primary risk addressed | Validation gate | Status |
| --- | --- | --- | --- | --- |
| Slice 1: Exception taxonomy narrowing | Replace broad catch-all handlers in reload/install/remove runtime paths with explicit exception classes where behavior is deterministic | Poor diagnosability from generic runtime-boundary failures | `uv --system-certs run pytest -q tests/extensions/brave_tui/test_tui_ext.py -k "reload or install or remove"` | Partially delivered: key boundaries were narrowed and observability was improved; a small number of deliberate isolation boundaries remain. |
| Slice 2: Install/runtime orchestration separation | Isolate extension source staging and managed-home install operations from interactive command dispatch glue | Coupled concerns increase regression blast radius and rollback complexity | `uv --system-certs run pytest -q tests/extensions/brave_tui/test_tui_ext.py -k "install or startup_reload"` | Delivered in current architecture: source install logic is split into dedicated installer components and runtime wiring is thinner. |
| Slice 3: Cleanup/teardown contract hardening | Stabilize extension removal teardown ordering for hot-load registry, extension state, status contributions, and capability handlers | Partial cleanup may leave stale runtime state | `uv --system-certs run pytest -q tests/extensions/brave_tui/test_tui_ext.py -k "remove or disable or enable"` | Delivered for planned scope: removal path now uses explicit cleanup order and safer registry boundaries. |

Residual follow-up notes:
- Keep deliberate isolation boundaries (`EventBus.publish`, worker runner boundaries) broad by design, but continue improving telemetry/detail when safe.
- Preserve slash-command behavior and extension source contracts in any future hardening pass.

## Automated TUI testing

- Run the full TUI component test suite with `uv run --system-certs pytest -q tests/extensions/brave_tui`.
- Run command-center UX regressions with `uv run --system-certs pytest -q tests/extensions/brave_tui/test_tui_app.py -k "focused_by_default or arrow_navigation_reveals_and_scrolls_suggestions_without_click"`.
