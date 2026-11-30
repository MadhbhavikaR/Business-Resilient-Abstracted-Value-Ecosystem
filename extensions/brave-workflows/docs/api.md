# workflows API

## CLI commands

| Command | Arguments | Exit codes | Output |
|---------|-----------|------------|--------|
| `workflow:list` | none | 0 | Workflow ids, or `(no workflows)` |
| `workflow:run` | `workflow_id` (positional, required), `inputs` (JSON object, optional) | 0 succeeded, 1 run failed or timed out, 2 usage error | Run id, status, run directory, and error |
| `workflow:resume` | `run_id` (positional, required) | 0 succeeded, 1 run failed or timed out, 2 usage error | Run id, status, run directory, and error |

A usage error names the fix. An invalid `inputs` value returns exit 2. A resume of an unknown run or a succeeded run returns exit 2.

## Run status

| Status | Meaning | Resume |
|--------|---------|--------|
| `succeeded` | Every step finished. | Rejected. |
| `failed` | A step or schema check failed. | Allowed. |
| `timed_out` | A harness call passed its time limit. | Allowed. |
| `cancelled` | The run was cancelled. | Allowed. |

A resumed run keeps the same run id, appends to `events.jsonl`, and starts at the saved position.

## Git transaction

Each run records the Git state when it starts. It records the start `HEAD` and a SHA-256 digest of each changed file.
When the run ends, it lists the files whose digest changed. Files under the runs directory are excluded.

| Condition | Effect | Event |
|-----------|--------|-------|
| `git` found and the run is in a repository | Run starts the transaction. The result lists `git_changes`. | `workflow.git.changes_recorded` |
| `git` not on `PATH` or not in a repository | Run continues. The result lists a warning with a `fix:` line. A log warning is written. | `workflow.git.disabled` |
| Snapshot cannot be written at start | Run status is `failed`. | `workflow.failed` |
| Change report fails at end | Run keeps its status. The result lists a warning. A log error is written. | none |

A resumed run keeps the snapshot from its first start. Changes made before a resume count as run changes.

## Services

| Service | Provided by | Type | Notes |
|---------|-------------|------|-------|
| `workflow.service` | `workflows` | `WorkflowService` | `list_workflows()`, `run(workflow_id, inputs)`, `run_directory(run_id)` |
| `agents.invoke.<harness>` | harness add-on | `HarnessService` | Called by AI steps through `CapabilityPort`. Required for AI steps. Supplied by `brave-harness-copilot` or `harness-pi`. |
| `interaction.request` | `brave-workflows` | `InteractionService` | Asks the user a question. Uses the peer `interaction.renderer.tui` when present, otherwise stdin. See [core-interaction.md](../../../docs/architecture/core-interaction.md). |

## Workflow operations

| Operation | Arguments | Result |
|-----------|-----------|--------|
| `brave://command` | `command` (text, required), `arguments` (object of declared inputs) | `{text, data, exit_code}` |

`brave://command` reads the `cli.commands` peer service. Only registered commands run. A command rejects an input it does not declare. A missing required input fails the step. A non-zero exit code fails the step.

## Declared workflows

`extension.yaml` lists workflow files under `workflows:`. The workflows service loads them at start.

| Rule | Detail |
|------|--------|
| Path | A `.yaml` or `.yml` file directly under `workflows/`. |
| Id | `<extension>:<id>`, where `<id>` is the `id` field in the file. |
| `<id>` | Must not contain `:`. |
| Duplicate id | The workflows service fails to start with `declared twice`. |
| CLI | `workflow:run <extension>:<id> '<json inputs>'`. |
| TUI | `/<extension>:<id> key=value ...`. Registered only when `tui.sdk` is present. |

A TUI token without `=` fails with a `fix:` line. A value that is valid JSON keeps its JSON type.

## Manifest capabilities

`extension.yaml` declares `workflow.service` and `interaction.request`. The first matches the key that `provide_services` exports. Consumers read `workflow.service`.

## Errors

| Condition | Error | Fix |
|-----------|-------|-----|
| Unknown workflow id | `ValueError` | Run `workflow:list` and use a listed id. |
| Missing `agents.invoke.<harness>` capability | `WorkflowError` | Enable the matching harness add-on, for example `brave-harness-copilot`. |
| Harness step fails to start its executable | `WorkflowError` | Run `<harness>:check` and install the executable. |
| Input fails the workflow input schema | `ValueError` | Fix the named input. |
| Resume of an unknown run (no checkpoint) | `ValueError` | Check the run id printed by `workflow:run`. |
| Resume of a succeeded run | `ValueError` | Start a new run with `workflow:run`. |
| Resume of a `running` run with a fresh heartbeat | `ValueError` | Stop the owning process, or wait until the heartbeat is older than `stale_run_seconds`. |
| Resume of a `running` run without a heartbeat | `ValueError` | Rerun the workflow. |
| Checkpoint written before resume support | `ValueError` | Rerun the workflow. |
| Harness call passes its time limit | Run status `timed_out` | Raise `harness_timeout_seconds` or the step `timeoutSeconds`, then `workflow:resume`. |
