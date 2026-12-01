# DOX: extensions

## Purpose

This folder contains first-party BRAVE extensions. Each extension has its own manifest, source package, settings, tests, and user help.

## Ownership

- `brave-auth/`: credential flows and authentication services.
- `brave-proxy/`: outbound proxy policy and connection checks.
- `brave-http-client/`: shared HTTP requests.
- `brave-terminal/`: shell command execution from the command center.
- `brave_tui/`: command center, dashboard, and terminal interface.
- `brave-workflows/`: workflow discovery and execution.
- Other extension folders own the feature named by their folder.

## Local contracts

- Use the extension folder name as the manifest `name`. Use lowercase letters, digits, hyphens, and underscores.
- Put the entry module under `src/`. Do not add a legacy source root.
- Every extension with `extension.yaml` must contain `extension.yaml`, `config.yaml`, and `resources/help/README.md`.
- Include `pyproject.toml` when the extension imports third-party Python packages. Do not declare BRAVE runtime-provided packages as third-party dependencies.
- Keep extension design and service documentation in `docs/`. Keep user instructions in `resources/help/`.
- Document every public command, setting, and capability. Link related pages from the extension's `docs/README.md`.
- Pin extension dependencies to exact versions. Use `name==version` or the mapping form with `source` set to `local:`, `git:`, `pypi:`, or `zip:`.
- Prefer `pypi:` or `git:` sources in committed manifests.
- Put extension defaults under `extensions.<name>.*`. These defaults have the lowest priority.
- Give `config.yaml` a `settings_schema.descriptions` block with `exact` and `regex` maps. Use `regex: {}` when no pattern is needed.
- Use `context.services["tui.sdk"]` for every TUI call. Do not import Textual.
- Do not add re-export helper modules for first-party internals.
- Do not add unknown fields to `extension.yaml`. The loader rejects them.
- If an extension gets tokens from the `auth` service, expose the provider name as a setting in its `config.yaml`. Configure the provider under `extensions.brave-auth.providers`.
- If an extension wraps a CLI that has its own login, use that CLI's login flow. Do not route it through `auth`.

## Work guidance

- Follow the `brave-extension-build` skill when you create or change an extension.
- Read the root and nearest extension `AGENTS.md` files before editing.
- Read the extension source before documenting behavior.
- Keep `docs/` for developers and `resources/help/` for users.
- Link related documents with relative paths.
- Keep each page focused on one topic. Put API contracts, configuration, setup, and user instructions on separate pages when that makes the information easier to find.
- Keep human documentation free of agent instructions. Put agent instructions in `AGENTS.md`.

## Verification

- `brave-core-sdk extension validate <dir>`
- `uv run --system-certs pytest -q extensions/<name>/tests` for each extension you change.
- For brave-mcp: `uv run --system-certs --with mcp==2.3.0 --with-editable extensions/brave-mcp pytest -q extensions/brave-mcp/tests`

## Child DOX Index

- [brave-harness-copilot](./brave-harness-copilot/AGENTS.md): GitHub Copilot CLI harness.
- [brave-auth](./brave-auth/AGENTS.md): authentication flows and credential services.
- [brave-marketplace](./brave-marketplace/docs/README.md): release catalogs and extension installation.
- [brave-mcp](./brave-mcp/AGENTS.md): exposes headless BRAVE commands as MCP tools over standard input and output.
- [brave-proxy](./brave-proxy/AGENTS.md): outbound proxy policy.
- [brave_tui](./brave_tui/AGENTS.md): command center and dashboard.
- [brave-http-client](./brave-http-client/AGENTS.md): shared HTTP client.
- [brave-browser-cdp](./brave-browser-cdp/README.md): browser capture and analysis.
- [brave-workflows](./brave-workflows/AGENTS.md): workflow runtime.
