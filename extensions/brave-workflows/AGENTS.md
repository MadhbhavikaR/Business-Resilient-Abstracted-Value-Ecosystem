# DOX: extensions/brave-workflows

## Purpose
Implements the BRAVE workflow runtime for Serverless Workflow Specification 1.0.0. The target is full normative task, control-flow, data-flow, error, event, and lifecycle conformance, with BRAVE operations integrated as an extension call target.

## Ownership
- `src/brave_workflows/kernel/`: run state, events, checkpoints, budgets, cancel tokens, clocks, and persistence.
- `src/brave_workflows/workflow/`: task dispatch, task executors, expression evaluation, call adapters, and workflow context.
- `src/brave_workflows/composition/`: runtime ports and executor wiring.
- `src/brave_workflows/services/`: CLI commands and service ports.
- `src/brave_workflows/git/`: git transactions and change reports.
- `src/brave_workflows/settings/`: workflow settings.

## Local Contracts
- Target exactly Serverless Workflow Specification 1.0.0 unless a later version is explicitly approved.
- Use the normative schema and conformance gate in [serverless-workflow-1.0.0-conformance.md](../../docs/architecture/serverless-workflow-1.0.0-conformance.md).
- Implement all twelve required task kinds: `call`, `do`, `emit`, `for`, `fork`, `listen`, `raise`, `run`, `set`, `switch`, `try`, and `wait`.
- Implement the standard runtime-expression, input/output/export, context, timeout, retry, error, flow-directive, event, and lifecycle semantics.
- Treat `brave://` as a registered extension call target. Never require standard calls to use it.
- Never silently ignore a valid specification field or task kind. Fail with a precise error only for invalid documents or unavailable configured integrations.
- Preserve enough execution state to resume nested, waiting, listening, and parallel work correctly.
- Keep `kernel/` free of imports from `workflow/`, `composition/`, `services/`, and harness code.
- Register adapters and handlers only in `composition/`.
- Keep BRAVE capability access behind ports and read capabilities through `context.services`.
- Pass large data by reference. Do not put file contents in a payload.
- Keep side effects behind explicit runtime ports.

## Work Guidance
- Read [core-workflow.md](../../docs/architecture/core-workflow.md) and the conformance matrix before changing runtime behavior.
- Use the official 1.0.0 CTK scenarios as behavioral acceptance tests.
- Add positive, negative, nested, recovery, timeout, and resume tests for every executor.

## Verification
- `uv run --system-certs pytest -q extensions/brave-workflows/tests`
- `uv run --system-certs pytest -q tests/core/workflow`
- `brave-core-sdk extension validate extensions/brave-workflows`
- The PR must remain draft until every conformance gate passes.
