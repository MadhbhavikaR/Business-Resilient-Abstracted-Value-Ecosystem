# DOX: extensions/brave-workflows

## Purpose
Runs the BRAVE-supported sequential subset of Serverless Workflow Specification 1.0. It owns run state, task transitions, checkpoints, and run events.

## Ownership
- `src/brave_workflows/kernel/`: run state, events, checkpoints, budgets, cancel tokens, and clocks.
- `src/brave_workflows/workflow/`: task adapters and step handlers for capability, command, and harness calls.
- `src/brave_workflows/composition/`: factory and wiring.
- `src/brave_workflows/services/`: CLI commands and service ports.
- `src/brave_workflows/git/`: git transactions and change reports.
- `src/brave_workflows/settings/`: workflow settings.

## Local Contracts
- Use Serverless Workflow 1.0 with `serverlessworkflow-sdk==2.0.0`. See [core-workflow.md](../../docs/architecture/core-workflow.md).
- The current runner supports sequential named tasks whose `call` is a `brave://` operation.
- Do not claim support for branches, loops, parallel tasks, or other task kinds until the runner implements and tests them.
- Keep `kernel/` free of imports from `workflow/`, `composition/`, `services/`, and harness code.
- Register adapters and handlers only in `composition/`.
- Read a capability through `context.services`. Fail with a clear message when it is `None`.
- Pass large data by reference. Do not put file contents in a payload.
- Keep side effects in the callable. Do not put them in workflow YAML.

## Work Guidance
- Read [core-workflow.md](../../docs/architecture/core-workflow.md) before you change a task type.
- Write a workflow definition under `workflows/` for every new flow.

## Verification
- `uv run --system-certs pytest -q extensions/brave-workflows/tests`
- `brave-core-sdk extension validate extensions/brave-workflows`
