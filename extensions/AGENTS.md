# DOX: extensions

## Purpose
Foundational and shipped extensions. Each folder is one extension. Each extension is independently deployable.

## Ownership
- `auth/`: credential and auth logic.
- `http-client/`: HTTP client service and screen.
- `terminal/`: shell command execution.
- `brave_tui/`: command center, dashboard, and master-key login.
- `workflows/`: Serverless Workflow runtime.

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

## Work Guidance
- Follow the `brave-extension-build` skill for any new extension.
- Run `brave-core-sdk extension validate <dir>` before you test an extension.
- Run a bare `./bin/brave-cli.sh <plugin-dir>` to check the extension loads.

## Verification
- `brave-core-sdk extension validate <dir>`
- `uv run --system-certs pytest -q tests/extensions`

## Child DOX Index
- [agents-harness-copilot](./agents-harness-copilot/AGENTS.md): GitHub Copilot CLI harness.
- [agents-harness-pi](./agents-harness-pi/AGENTS.md): pi RPC harness.
- [auth](./auth/AGENTS.md): auth popups and credential services.
- [brave_tui](./brave_tui/AGENTS.md): command center and dashboard.
- [http-client](./http-client/AGENTS.md): HTTP client extension.
- [workflows](./workflows/AGENTS.md): workflow runtime.
