# DOX: examples/extensions/workflow-dsl-demo

## Purpose
Example extension for workflow DSL orchestration over peer capabilities.

## Local Contracts
- Keep runtime screen contracts in `src/workflow_screen/` (`workflow.bsml`, `workflow.tcss`, controller/model/cli modules).
- Keep component fragments in `src/workflow_screen/components/`.
- Keep workflow definitions under `workflows/` and keep command behavior aligned with those files.

## Verification
- `uv run --system-certs pytest -q tests/extensions/test_hello_world_example.py -k workflow_dsl`

## Current State Check (2026-10-31)
- Reviewed against the current repository tree and module layout.
- Keep this contract aligned with future structural changes in this subtree.
