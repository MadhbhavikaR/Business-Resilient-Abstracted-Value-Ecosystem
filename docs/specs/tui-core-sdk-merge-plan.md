# TUI/Core SDK Merge Plan

## Quick start

- **Goal:** converge on `brave_core_sdk` + `brave_tui_sdk` as the public SDK surface while preserving extension independence.
- **Execution mode:** staged migration with contract checks at every wave.
- **Primary risk:** import/packaging drift during staged rewiring.

## Target state

- `brave_core_sdk` is the extension-facing core contract package.
- `brave_tui_sdk` is the extension-facing TUI contract/runtime package.
- Extensions consume SDK contracts directly; no dual-surface shim dependence.

## Current vs target map

| Concern | Current | Target |
|---|---|---|
| Core public contracts | `src/brave_sdk/*` | `src/brave_core_sdk/*` |
| Core runtime implementation | `src/brave/*` | `src/brave/*` with imports rewired to `brave_core_sdk` |
| TUI SDK contracts/runtime | `src/brave_tui_sdk/*` (wrapper-heavy) | reference-aligned `src/brave_tui_sdk/*` parser/registry/events/app modules |
| Wheel packaging | `packaging/brave-sdk`, `packaging/brave-tui-sdk`, `packaging/brave-core` | two-SDK strategy with `brave_core_sdk` + `brave_tui_sdk` |
| Extension import usage | direct `brave_sdk` usage | `brave_core_sdk` + `brave_tui_sdk` contracts |

## Touchpoints requiring migration

- `src/brave/core/extensions/*`
- `src/brave/core/bus/*`
- foundational extensions:
  - `extensions/auth/auth_ext.py`
  - `extensions/http-client/http_ext.py`
  - `extensions/brave_tui/tui_ext.py`
- SDK parity tests in `tests/`
- packaging metadata in `packaging/*/pyproject.toml` and `bin/build.sh`
- architecture/reference docs in `docs/architecture/`

## Migration waves

### Wave 1 — `brave_core_sdk` foundation

- **Status:** `done`
1. create `src/brave_core_sdk` contracts
2. migrate contract imports from `brave_sdk` to `brave_core_sdk`
3. add/adjust tests for new contract package

### Wave 2 — `brave_tui_sdk` runtime alignment

- **Status:** `done`
1. port/adapt runtime modules (app/parser/registry/events) into `src/brave_tui_sdk`
2. reconcile wrappers and extension-facing APIs
3. add parser/registry/app contract coverage

### Wave 3 — shared slash-command workflow DSL

- **Status:** `planned`
1. define shared DSL + variable-passing contracts in `brave_core_sdk`
2. integrate DSL execution with extension command workflows
3. add cross-extension composition tests

### Wave 4 — packaging + docs + validation closeout

- **Status:** `in_progress`
1. finalize two-SDK packaging strategy
2. complete architecture/reference docs refresh
3. run repository validation gates and resolve regressions

## Hard constraints

- No silent behavior changes during import rewiring.
- Keep extension wheels independently installable.
- Preserve explicit error surfaces; no broad suppression.
- Update docs/spec references in the same commit as contract changes.

## Validation gates

- `uv run --system-certs ruff check src tests extensions`
- `uv run --system-certs pytest -q`
- `uv run --system-certs sphinx-build -b html docs/sphinx docs/sphinx/_build/html`
- `./bin/build.sh --target core`

## Risk controls

- Validate each wave before proceeding.
- Keep migration PRs/changesets narrow and reversible.
- Preserve test evidence for import-boundary changes.
