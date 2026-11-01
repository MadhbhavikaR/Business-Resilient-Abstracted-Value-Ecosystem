# examples/ — Sample extensions and templates

## Purpose
Runnable reference material for extension authors. The examples now form a complete SDK demo suite:

- `component-playground`: one-component-per-page showcase with per-usecase split panes.
- `inter-extension-communication-demo`: direct cross-extension capability collaboration.
- `workflow-dsl-demo`: workflow DSL orchestration over the other example capabilities.

## Ownership
- `extensions/<name>/extension.yaml` — required manifest: identity plus `entry_point` (`module:attribute`)
- `extensions/<name>/config.yaml` — optional default values; loaded as the lowest-precedence config layer, namespaced under `extensions.<name>.*`
- `extensions/<name>/*.py` — entry module and helper modules; extension class must subclass `ExtensionContract` and its no-argument constructor must set the manifest's name
- `extensions/<name>/resources/help/README.md` — mandatory manual index linking extension markdown help pages
- `extensions/<name>/src/<screen_family>/` — required runtime screen contract ownership (`*.bsml` + `*.tcss` + controller/model/cli modules)

## Local Contracts
- Plugin directories must load without installation: the loader adds them to `sys.path`.
- Examples may only import from `brave.core` (and stdlib) plus optional UI/runtime packages already shipped in this repo.
- The suite must demonstrate all core authoring surfaces: CLI outputs, TUI command registration, workspace rendering, status/icon contributions, state usage, capability invocation, and service-based extension collaboration.

## Work Guidance
- Keep examples practical and copy-ready for extension authors.
- Prefer deterministic, typed contracts (Pydantic models and stable payload structures).
- When adding new SDK capabilities, update the most relevant example extension and its help docs.
- Keep runtime screen contracts only in `src/<screen_family>/`.

## Verification
- `uv run --system-certs pytest -q`
- `./bin/brave-cli.sh examples/extensions` executes the example stack in CLI mode.
- `./bin/brave-cli.sh extensions/http-client extensions/auth extensions/brave_tui examples/extensions` launches TUI with examples loaded.
- Suggested walkthrough order in TUI:
  1. `/component-playground:overview`
  2. `/component-playground:snippet status-footer`
  3. `/inter-extension-demo:path`
  4. `/inter-extension-demo:read`
  5. `/workflow-dsl-demo:start`

## Child DOX Index
- [extensions/AGENTS.md](./extensions/AGENTS.md)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
