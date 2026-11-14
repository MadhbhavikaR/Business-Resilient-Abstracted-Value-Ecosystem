# workflow:resume

Continue a stopped workflow run from its last checkpoint.

## Inputs

| Name | Type | Default | Choices | Required |
|------|------|---------|---------|----------|
| `run_id` | string | none | any run id in `<runs_dir>` | yes (positional) |

## Valid combinations

| Run status in checkpoint | Result | Exit code |
|--------------------------|--------|-----------|
| `failed` | The run continues from the saved position. It ends as `succeeded`, `failed`, or `timed_out`. | 0 or 1 |
| `timed_out` | The run continues from the saved position. It ends as `succeeded`, `failed`, or `timed_out`. | 0 or 1 |
| `cancelled` | The run continues from the saved position. | 0 or 1 |
| `running` with a heartbeat older than `stale_run_seconds` | The run is treated as killed. It continues from the saved position. | 0 or 1 |
| `running` with a fresh heartbeat | Rejected. The run may still have a live owner. | 2 |
| `running` without a heartbeat | Rejected. Rerun the workflow. | 2 |
| `succeeded` | Rejected. No work runs. | 2 |

Completed steps keep their stored outputs. They do not run again.
The run keeps its run id. Events append to `events.jsonl`.

## Invalid inputs

| Error text | Fix |
|------------|-----|
| `no checkpoint for run '<id>'. fix: check the run id with the run directory printed by workflow:run` | Use the run id printed by `workflow:run`. |
| `run '<id>' already succeeded. fix: start a new run instead` | Run `workflow:run` to start a new run. |
| `run '<id>' may still be running (last heartbeat N s ago, stale limit M s). fix: stop the process that owns the run, or wait until the run is stale` | Stop the owning process, or wait until the heartbeat is stale. |
| `run '<id>' is marked running but has no heartbeat. fix: rerun the workflow` | Rerun the workflow. |
| `checkpoint for run '<id>' has no inputs. fix: rerun the workflow, ...` | Rerun the workflow. The checkpoint format predates resume support. |

## Example

```bash
brave exec --extension ./extensions/workflows workflow:resume run-3f2a9c
```

Status: unverified on a live BRAVE host. Covered by unit tests.

## Output

The command prints the run id, the final status, and the run directory.
It prints `error:` when the run fails or times out.
