# extensions/ — top-level foundational extensions

## Purpose
Independently developed BRAVE extension plugins that other extensions depend on (currently `http-client`, `auth`, `brave_tui`); each plugin directory is a self-contained loader target.

## Ownership
One subdirectory per extension, following this required layout:

- `extension.yaml`
- `config.yaml`
- `src/` (all Python code and packages)
- `docs/`
- `tests/`
- `workflows/`
- `resources/help/` (manual pages)

## Local Contracts
- Apply src/brave conventions: one class per file, full import paths for core packages (`from brave.core...`), bare imports within a plugin.
- Service providers expose services via `provide_services(context)`; consumers declare providers in manifest `dependencies`, and optional names under `required_capabilities`.
- Dependency entries must pin exact extension versions and may include install source refs:
  - string form: `name==1.2.3`
  - mapping form: `name`, `version`, optional `source`
  - supported `source` schemes: `local:<path>`, `git:<repo>`, `pypi:<package>`, `zip:<archive>`
  - committed manifests should prefer `pypi:`/`git:` sources; reserve `local:`/`zip:` for local development/testing.
- Plugin default values resolve under `extensions.<name>.*` with lowest precedence.
- Every extension must include `resources/help/README.md` as a manual index and at least one linked markdown help page.
- `src/<screen_family>/` owns active runtime view contracts (`<screen_family>.bsml` + `<screen_family>.tcss`) and those assets must be consumed by extension code during rendering (not kept as placeholders only).
- Runtime screen assets must live only in `src/<screen_family>/`.
- Every extension `config.yaml` must include `settings_schema.descriptions` (`exact`, optional `regex`) and every flattened leaf key must resolve to a description.
- First-party extensions in this repository must follow standard package naming where applicable.
- Package names must be extension-scoped to avoid cross-extension import collisions.
- Legacy extension roots without `src/` are unsupported.
- Standard roles:
  - `workflow/` for slash-command handlers and execution orchestration.
  - `workspace/` for workspace renderers/forms/presenters.
  - `statusbar/` for footer/header status contribution logic.
  - `sdk/` for extension-facing SDK surfaces.
  - `models/` for stable data contracts.
  - `services/` for IO/integration implementations.
- Avoid re-export helper modules for first-party extension internals; keep direct imports to canonical modules.
- TUI-facing extensions must use `context.services["tui.sdk"]` for runtime interactions (commands/capabilities/events/surfaces/status/notifications/workflow/runtime) and must not directly couple extension business logic to Textual APIs.
- New extension development must follow [docs/architecture/extension-authoring-rules.md](../docs/architecture/extension-authoring-rules.md).

## Work Guidance
- Keep foundational extensions stdlib-only unless a dependency is justified in `docs/specs/`.
- Keep HTTP/auth service-provider internals class-encapsulated; helper behavior should live on the owning service class (for example as private/static methods), not as module-level free functions.
- Test plugins against live local servers/services rather than mocks where practical; tests mirror plugin modules under tests/extensions/.
- If `src/brave_tui_sdk/` changes, regenerate `docs/architecture/tui-sdk-reference.md` with `uv run --system-certs python docs/architecture/tools/generate_tui_sdk_reference.py`.

## Verification
- `uv run --system-certs pytest -q` and `uv run --system-certs ruff check src tests extensions`.
- A bare `./bin/brave-cli.sh <plugin-dir>` must start cleanly (service providers publish no outputs).

## Child DOX Index
- `http-client/` — shared HTTP service provider extension.
- `auth/` — OAuth token provider extension using HTTP service + secret store.
- `brave_tui/` — Textual shell/runtime extension and in-app orchestration kernel.
- [auth/AGENTS.md](./auth/AGENTS.md)
- [http-client/AGENTS.md](./http-client/AGENTS.md)
- [brave_tui/AGENTS.md](./brave_tui/AGENTS.md)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
