# DOX: examples/extensions/inter-extension-communication-demo

## Purpose
Example extension for cross-extension capability and service collaboration.

## Local Contracts
- Keep runtime screen contracts in `src/inter_demo_screen/` (`inter_demo.bsml`, `inter_demo.tcss`, controller/model/cli modules).
- Keep component fragments in `src/inter_demo_screen/components/`.
- Keep command handlers and service integration deterministic and typed.

## Verification
- `uv run --system-certs pytest -q tests/extensions/test_hello_world_example.py -k inter_extension`

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
