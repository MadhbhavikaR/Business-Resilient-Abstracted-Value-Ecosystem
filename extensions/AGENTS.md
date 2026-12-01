# DOX: extensions

## Purpose
Foundational and shipped extensions. Each folder is one extension. Each extension is independently deployable.

## Ownership
- `brave-auth/`: credential and auth logic.
- `brave-proxy/`: outbound auth preflight and proxy environment policy.
- `brave-http-client/`: HTTP client service and screen.
- `brave-terminal/`: shell command execution.
- `brave_tui/`: command center, dashboard, and master-key login.
- `brave-workflows/`: Serverless Workflow runtime.

## Local Contracts
- Use the extension folder name as the extension `name`. Use lowercase letters, digits, `-`, and `_`.
- Put the entry module under `src/`. Legacy roots without `src/` are unsupported.
- Every extension must contain `extension.yaml`, `config.yaml`, `pyproject.toml`, `resources/help/README.md`, and `docs/`.
- Pin every dependency to an exact version. Use `name==version` or the mapping form with `source` set to `local:`, `git:`, `pypi:`, or `zip:`.
- Prefer `pypi:` or `git:` sources in committed manifests.
- Put plugin defaults under `extensions.<name>.*`. These defaults have the lowest precedence.
- Give `config.yaml` a `settings_schema.descriptions` block with `exact` and `regex` maps. Use `regex: {}` when you need no pattern.
- Use `context.services["tui.sdk"]` for every TUI call. Do not import Textual.
- Do not add re-export helper modules for first-party internals.
- Do not add unknown fields to `extension.yaml`. The loader rejects them.
- If an extension gets tokens from the `auth` service, expose the provider name as a setting in its `config.yaml`, for example `auth_provider`. Follow the `brave-marketplace` pattern. Configure the provider itself under `extensions.brave-auth.providers`, not in the extension.
- If an extension wraps a CLI that has its own login, do not add an auth provider setting. Hand sign-in to that CLI, for example `copilot login`. Do not route it through `auth`.

## Work Guidance
- Follow the `brave-extension-build` skill for any new extension.
- Run `brave-core-sdk extension validate <dir>` before you test an extension.
- Run a bare `./bin/brave-cli.sh <plugin-dir>` to check the extension loads.

## Verification
- `brave-core-sdk extension validate <dir>`
- `uv run --system-certs pytest -q extensions/<name>/tests` for each extension you change.
- `uv run --system-certs --with mcp==2.3.0 --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests` for brave-mcp.

## Child DOX Index
- [brave-harness-copilot](./brave-harness-copilot/AGENTS.md): GitHub Copilot CLI harness.
- [brave-auth](./brave-auth/AGENTS.md): auth popups and credential services.
- [brave-marketplace](./brave-marketplace/README.md): marketplace catalog and install manager.
- [brave-mcp](./brave-mcp/AGENTS.md): exposes headless BRAVE commands as MCP tools over stdio.
- [brave-proxy](./brave-proxy/AGENTS.md): outbound auth preflight and proxy environment policy.
- [brave_tui](./brave_tui/AGENTS.md): command center and dashboard.
- [brave-http-client](./brave-http-client/AGENTS.md): HTTP client extension.
- [brave-browser-cdp](./brave-browser-cdp/README.md): captures a web page over CDP in Edge and writes screen specs.
- [brave-workflows](./brave-workflows/AGENTS.md): workflow runtime.
