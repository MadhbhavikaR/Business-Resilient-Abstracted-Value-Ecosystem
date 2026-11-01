# tests/ — test suite

## Purpose
Pytest suite mirroring `src/brave` exactly (e.g. `src/brave/core/bus/bus.py` to `tests/core/bus/test_bus.py`).

## Ownership
- One test module per source module; package-level behavior may use a single `test_<package>.py`.

## Local Contracts
- No `__init__.py` files; pytest runs with importlib import mode and `pythonpath = ["src"]` (configured in pyproject).
- Tests must not share mutable state between test functions.
- Assert on contracts documented in `docs/` and `docs/specs/`, not on implementation details.

## Work Guidance
- Add tests for every new source module in the same task that adds the module.

## Verification
- `uv run --system-certs pytest -q` — the whole suite green is the gate.

## Child DOX Index
Not yet populated.

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
