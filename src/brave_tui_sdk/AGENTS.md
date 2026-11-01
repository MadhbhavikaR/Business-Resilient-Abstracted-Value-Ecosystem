# DOX: src/brave_tui_sdk

## Purpose
Owns the TUI extension SDK facade and namespace APIs exposed to other extensions.

## Ownership
Owned by this folder; parent `src/AGENTS.md` defines broader package-level contracts.

## Local Contracts
- Keep SDK namespaced APIs stable (`commands`, `capabilities`, `events`, `surfaces`, `status`, `notifications`, `artifacts`, `state`, `workflow`, `runtime`).
- SDK modules may depend on runtime contracts but must not introduce direct domain-extension coupling.

## Work Guidance
Prefer additive SDK evolution; avoid breaking existing extension call patterns.

## Verification
- `uv run --system-certs pytest -q tests/extensions/brave_tui/sdk/test_sdk_contract.py`
- `uv run --system-certs ruff check src tests`

## Child DOX Index
(none)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
