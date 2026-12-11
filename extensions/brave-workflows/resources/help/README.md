# Workflows Manual Index

Runs the BRAVE-supported sequential subset of Serverless Workflow 1.0. AI tasks run through a
harness add-on that provides an `agents.invoke.<harness>` capability. The workflow engine controls
task sequencing and checkpoints.

## Pages

- [Runtime spec](../../../../docs/architecture/core-workflow.md)
- [workflow:list](workflow-list.md)
- [workflow:run](workflow-run.md)
- [workflow:resume](workflow-resume.md)

## Commands

| Command | Purpose |
|---|---|
| `workflow:list` | List the workflows in the `workflows_dir` setting. |
| `workflow:run <workflow_id> [inputs]` | Run one workflow. `inputs` is a JSON object. |
| `workflow:resume <run_id>` | Continue a stopped run from its last checkpoint. |

Example:

```bash
brave exec --extension ./extensions/brave-workflows workflow:list
brave exec --extension ./extensions/brave-workflows workflow:run draft_summary '{"topic":"BRAVE"}'
brave exec --extension ./extensions/brave-workflows workflow:resume run-3f2a9c
```

Exit codes: `0` succeeded, `1` run failed or timed out, `2` usage error.

## Declared workflows

Other extensions can ship workflows. Their ids look like `<extension>:<id>`.

- CLI: `brave exec --extension ./extensions/brave-workflows workflow:run <extension>:<id> '{"key":"value"}'`
- TUI: `/<extension>:<id> key=value`

The TUI form exists only when the TUI is running.

## Run status

| Status | Meaning |
|---|---|
| `succeeded` | Every step finished. |
| `failed` | A step or schema check failed. |
| `timed_out` | A harness call passed its time limit. Resume it with `workflow:resume`. |
| `cancelled` | The run was cancelled. |

## Harnesses

Harness AI steps call `agents.invoke.<harness>`. Enable the add-on for each harness you use:

- `copilot`: GitHub Copilot CLI. Enable `brave-harness-copilot`. Set `default_harness: copilot`, or name it per step.
- `pi`: pi RPC mode. Enable `harness-pi`. Set `default_harness: pi`, or name it per step.

If the add-on is not enabled, a harness step fails with a `fix:` line.

## Run output

Each run writes to `<runs_dir>/<run_id>/`:

- `checkpoint.json`: state after the last completed step, with the run status, inputs, step outputs, and the next position.
- `events.jsonl`: one event per line, in order. A resumed run appends to this file.

## Workflow operations

| Operation URI | Use |
|---|---|
| `brave://harness/invoke` | One AI step. Arguments: `prompt`, `outputSchema`, `harness`, `model`, `maxAttempts`, `timeoutSeconds`, `workingDirectory`, `options`, `mcpServers`. `mcpServers` is a list of MCP server objects with `name`, `command`, and optional `args`, `env`, and `secret_refs`. The harness must support it, or the step fails. |
| `brave://validate/json-schema` | Deterministic check. Arguments: `value`, `schema`. |
| `brave://capability/<service>:<method>` | Call a public method on a peer extension service. |
| `brave://command` | Run a registered CLI command. Arguments: `command` (the name, for example `demo:echo`), `arguments` (a map of declared inputs). Unknown commands and undeclared inputs fail with a `fix:` line. A non-zero exit fails the step. |
