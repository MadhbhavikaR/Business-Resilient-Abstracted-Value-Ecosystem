# workflows

The `workflows` extension runs Serverless Workflow 0.8 definitions. It owns
the spec, the run state, the step control loop, and the checkpoints.

It does not own LLM harnesses. AI steps call the `agents.invoke.<harness>`
capability. The harness add-ons provide it.

## Setup

Run the extension from a repository checkout:

```shell
brave exec --extension extensions/workflows workflow:list
brave exec --extension extensions/workflows workflow:run <workflow_id> --inputs '{"key": "value"}'
```

Enable a harness add-on next to it, for example `agents-harness-copilot` or
`agents-harness-pi`. A harness step calls `agents.invoke.<harness>:invoke`.
Without that capability, a run with an AI step fails with a `fix:` line.

## Responsibilities

- Discover and load workflows from `workflows/`.
- Run steps in order.
- Track run status and write checkpoints.
- Call AI steps through the harness contract.
- Call platform capabilities through the capability port.

## Limits

- Git support records changes only. It does not isolate or roll back changes.
- `brave://command` runs only commands that the platform registers under `cli.commands`. It rejects any other name and any undeclared input.
- `interaction.request` runs through the TUI renderer when the TUI is present. Otherwise it reads from stdin. Live TUI behaviour is UNVERIFIED.
- Live harness runs are not verified against the real binaries.
- A killed process leaves its run as `running` on disk. The run writes a heartbeat at each checkpoint. Resume accepts a `running` run only when its heartbeat is older than `stale_run_seconds` (default 1800). The limit must exceed `harness_timeout_seconds` multiplied by `harness_max_attempts`.

See [api.md](api.md) for the command and service contract, and
[docs/architecture/core-workflow.md](../../../docs/architecture/core-workflow.md)
for the status and gap list.
