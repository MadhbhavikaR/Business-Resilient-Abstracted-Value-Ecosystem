# src/ — BRAVE Python package

## Purpose
Source code for BRAVE runtime implementation and public SDK contracts.
- `brave/` contains the core runtime, engine, workflows, config, secrets, and composition root.
- `brave_core_sdk/` contains extension-facing core contracts published for external extension repositories.
- `brave_tui_sdk/` contains TUI SDK contracts published for extension-level TUI integrations.

## Ownership
- `brave/core/bus/` — output bus transport; contracts in [docs/architecture/core-bus.md](../docs/architecture/core-bus.md)
- `brave/core/extensions/` — extension system; contracts in [docs/architecture/core-extensions.md](../docs/architecture/core-extensions.md)
- `brave/core/config/` — configuration layers and resolution; contracts in [docs/architecture/core-config.md](../docs/architecture/core-config.md)
- `brave/engine/`, `brave/run.py` — demo wiring and CLI; contracts in [docs/architecture/engine.md](../docs/architecture/engine.md)
- `brave/core/secrets/` — user home + encrypted secret store; contracts in [docs/architecture/core-secrets.md](../docs/architecture/core-secrets.md)
- `brave/core/workflow/` — framework-level workflow DSL execution engine; contracts in [docs/architecture/core-workflow.md](../docs/architecture/core-workflow.md)
- `brave/bootstrap.py` — single composition root for core services
- `brave_core_sdk/` — public extension contracts (`ExtensionContract`, `Output`, CLI contract types)
- `brave_tui_sdk/` — public TUI SDK contracts (`TuiExtensionSdk`, event/workflow/surface model contracts)

## Local Contracts
- One class per file across the package; module-level helper functions may sit alongside.
- Public API of a subpackage is declared via re-exports in its `__init__.py`.
- Imports use full paths (`from brave.core.bus.output import Output` or `from brave_core_sdk import Output`).
- External extension repositories should import contracts from `brave_core_sdk`.

## Work Guidance
- Keep bus behavior pull-based and synchronous; do not add push delivery or persistence here.
- New core services get their own module plus a mirrored test under `tests/`.
- Changes to SDK contracts must include docs updates and re-export checks in core modules.

## Verification
- `uv run --system-certs pytest -q` and `uv run --system-certs ruff check src tests` must pass.

## Child DOX Index
Not yet populated — add an entry when a subpackage grows its own durable rules.

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
