# DOX: examples/extensions

## Purpose
Defines the shared contract for all example extension plugin directories.

## Local Contracts
- Every example extension must keep the canonical plugin layout:
  - `extension.yaml`
  - `config.yaml`
  - `src/`
  - `resources/help/README.md`
  - `docs/`
  - `tests/`
  - `workflows/`
- Runtime screen assets must be owned in `src/<screen_family>/` and loaded from extension code.
- `entry_point` values in `extension.yaml` must resolve to importable modules in `src/`.
- Keep example behavior deterministic and runnable in CLI and TUI modes.

## Verification
- `uv run --system-certs ruff check examples`
- `uv run --system-certs pytest -q tests/extensions/test_hello_world_example.py`
- `./bin/brave-cli.sh examples/extensions`

## Child DOX Index
- [component-playground/AGENTS.md](./component-playground/AGENTS.md)
- [inter-extension-communication-demo/AGENTS.md](./inter-extension-communication-demo/AGENTS.md)
- [workflow-dsl-demo/AGENTS.md](./workflow-dsl-demo/AGENTS.md)

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
