# DOX: examples/extensions/component-playground

## Purpose
Component showcase example for BRAVE extension authoring patterns.

## Local Contracts
- Keep runtime screen contracts in `src/playground_screen/` (`playground.bsml`, `playground.tcss`, controller/model/cli modules).
- Keep per-section BSML fragments in `src/playground_screen/components/`.
- Keep `extension.yaml` entry point mapped to an importable module in `src/`.
- Keep help docs in `resources/help/` aligned with command and screen behavior.

## Verification
- `uv run --system-certs pytest -q tests/extensions/test_hello_world_example.py -k component_playground`

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
