# DOX: extensions/brave_tui/tui_workflows

## Purpose
Owns workflow runtime engine and workflow model contracts for the TUI extension.

## Ownership
Owned by this folder; parent `extensions/brave_tui/AGENTS.md` defines shell/runtime-wide contracts.

## Local Contracts
- Keep workflow state and transition contracts explicit and deterministic.
- Workflow runtime emits structured lifecycle events and honors locked-mode interactions.
- Models stay immutable where currently declared frozen dataclasses.

## Work Guidance
Preserve behavioral stability for existing workflow command and persistence integrations.

## Verification
- `uv run --system-certs pytest -q tests/extensions/brave_tui/workflows/test_workflow_models.py tests/extensions/brave_tui/workflows/test_workflows.py`
- `uv run --system-certs ruff check extensions/brave_tui tests/extensions/brave_tui`

## Child DOX Index
(none)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
