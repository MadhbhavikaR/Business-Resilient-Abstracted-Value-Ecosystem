# BRAVE Stabilization & Refactor Plan (2026-10-26)

## Quick start

- **Objective:** stabilize runtime behavior first, then apply low-risk refactors.
- **Current status:** baseline gates passed and scoped tasks completed for this pass.
- **Primary validation gates:**
  - `uv run --system-certs pytest -q`
  - `uv run --system-certs ruff check src tests extensions`
  - `uv run --system-certs ruff format --check src tests extensions`
  - `uv build` (for packaging sanity)

## Scope and non-goals

### In scope

1. remove duplication in auth device-code popup orchestration
2. preserve workflow/runtime behavior while refactoring
3. keep build/lint/test/doc generation flow consistent with repository contracts
4. align TUI command contracts and docs

### Out of scope

- broad architecture rewrites
- behavior-changing UI redesign
- replacing existing extension boundaries

## Baseline evidence (captured in this workspace)

- Python: `3.9.6`
- Tests: pass (`455 passed` at baseline capture time)
- Lint: pass
- Format gate: pass after remediation
- Build: pass (`uv build` produced wheel + sdist)

## Completed tasks

### Task 1 — Establish reliability baseline

- **Status:** `done`
- **Actions:**
  - ran test/lint/format/build gates
  - captured outcomes as baseline evidence

### Task 2 — Refactor duplicated auth popup flow

- **Status:** `done`
- **Actions:**
  - consolidated verification URL extraction
  - extracted popup open/close helpers
  - applied helpers to both MSAL and endpoint-based device-code flows
- **Constraint preserved:** no behavior change for cancellation, notification, or popup-close guarantees

### Task 3 — Validate no behavioral regressions

- **Status:** `done`
- **Actions:**
  - ran targeted auth tests
  - reran full suite and lint

### Task 4 — Documentation alignment

- **Status:** `done`
- **Actions:**
  - updated extension architecture docs for device-code popup and cancellation guarantees
  - persisted this plan as execution evidence

### Task 5 — Format quality gate closure

- **Status:** `done`
- **Actions:**
  - applied Ruff formatting to `src`, `tests`, `extensions`
  - reran lint + format-check + tests + build

### Task 6 — TUI command contract alignment

- **Status:** `done`
- **Actions:**
  - standardized auth command contract to `/login <provider>`
  - constrained provider suggestions to `/login`
  - added/updated regression tests
  - corrected stale command references in docs/help

### Task 7 — Build process standardization

- **Status:** `done`
- **Actions:**
  - standardized UV invocation in `bin/build.sh`
  - removed non-UV `python -m ...` paths from build/documented flows
  - retained mandatory lint + format + test pre-build gates
  - preserved core + SDK wheel build order
  - synced docs with actual gates

### Task 8 — TUI shell frame rework

- **Status:** `done`
- **Actions:**
  - moved command center into workspace boundary
  - added SDK controls for show/hide command center
  - implemented 3-line footer contract
  - required tooltip validation for footer icons
  - removed `header_rows` / `footer_rows` config surface usage

## Deferred follow-ups

1. decide whether root-level release artifact generation belongs in `./bin/build.sh` or remains a separate release step
2. execute finalized release gates against the target supported runtime version matrix

## Cross-reference contracts

- Root contract: [../../AGENTS.md](../../AGENTS.md)
- Build/runtime contracts: [../../bin/AGENTS.md](../../bin/AGENTS.md)
- Extension authoring baseline: [../architecture/extension-authoring-rules.md](../architecture/extension-authoring-rules.md)
