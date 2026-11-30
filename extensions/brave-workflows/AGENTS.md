# DOX: extensions/brave-workflows

## Purpose
Runs Serverless Workflow 0.8 definitions. It owns run state, step transitions, checkpoints, and run events.

## Ownership
- `src/brave_workflows/kernel/`: run state, events, checkpoints, budgets, cancel tokens, and clocks.
- `src/brave_workflows/workflow/`: step handlers for capability, command, eventing, and harness steps.
- `src/brave_workflows/composition/`: factory and wiring.
- `src/brave_workflows/services/`: CLI commands and service ports.
- `src/brave_workflows/git/`: git transactions and change reports.
- `src/brave_workflows/settings/`: workflow settings.

## Local Contracts
- Use Serverless Workflow 0.8 only. See [ADR-0020](../../docs/adr/adr-0020-adopt-serverless-workflow-as-the-only-workflow-format.md).
- Keep `kernel/` free of imports from `workflow/`, `composition/`, `services/`, and harness code.
- Register adapters and handlers only in `composition/`.
- Read a capability through `context.services`. Fail with a clear message when it is `None`.
- Pass large data by reference. Do not put file contents in a payload.
- Keep side effects in the callable. Do not put them in workflow YAML.

## Work Guidance
- Read [core-workflow.md](../../docs/architecture/core-workflow.md) before you change a step type.
- Write a workflow definition under `workflows/` for every new flow.

## Verification
- `uv run --system-certs pytest -q extensions/brave-workflows/tests`
- `brave-core-sdk extension validate extensions/brave-workflows`
