# workflows

The `workflows` extension runs the BRAVE-supported sequential subset of Serverless Workflow Specification 1.0 using SDK v2.0.0. It owns the run state, task control loop, and checkpoints.

It does not own LLM harnesses. AI steps call the `agents.invoke.<harness>`
capability. The harness add-ons provide it.

## Setup

Run the extension from a repository checkout:

```shell
brave exec --extension extensions/brave-workflows workflow:list
brave exec --extension extensions/brave-workflows workflow:run <workflow_id> --inputs '{"key": "value"}'
```

Enable a harness add-on next to it, for example `brave-harness-copilot` or
`harness-pi`. A harness step calls `agents.invoke.<harness>:invoke`.
Without that capability, a run with an AI step fails with a `fix:` line.

## Responsibilities

- Discover and load workflows from `workflows/`.
- Run sequential named tasks in order.
- Track run status and write checkpoints.
- Call AI steps through the harness contract.
- Call platform capabilities through the capability port.

## Limits

- Git support records changes only. It does not isolate or roll back changes.
- `brave://command` runs only commands that the platform registers under `cli.commands`. It rejects any other name and any undeclared input.
- `interaction.request` runs through the TUI renderer when the TUI is present. Otherwise it reads from stdin.
- A killed process leaves its run as `running` on disk. The run writes a heartbeat at each checkpoint. Resume accepts a `running` run only when its heartbeat is older than `stale_run_seconds` (default 1800). The limit must exceed `harness_timeout_seconds` multiplied by `harness_max_attempts`.

See [api.md](api.md) for the command and service contract, including declared workflows.
For the runtime spec, see [docs/architecture/core-workflow.md](../../../docs/architecture/core-workflow.md).
