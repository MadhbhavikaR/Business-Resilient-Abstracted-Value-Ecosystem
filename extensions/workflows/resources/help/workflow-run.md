# workflow:run

Run one Serverless agentic workflow from start to finish.

## Inputs

| Name | Type | Default | Choices | Required |
|------|------|---------|---------|----------|
| `workflow_id` | string | none | ids from `workflow:list` | yes (positional) |
| `inputs` | JSON object text | `{}` | keys from the workflow input schema | no |

## Valid combinations

| `inputs` value | Result | Exit code |
|----------------|--------|-----------|
| omitted | Run uses the workflow default inputs. | 0 or 1 |
| valid JSON object that matches the schema | Run uses the given values. | 0 or 1 |
| valid JSON object that fails the schema | Run does not start. | 2 |

Exit 0 means the run succeeded. Exit 1 means the run failed or timed out.

## Invalid inputs

| Error text | Fix |
|------------|-----|
| `unknown workflow '<id>'` | Run `workflow:list` and use a listed id. |
| input validation error that names the key | Fix the named input. |
| invalid JSON text | Pass a JSON object, for example `'{"topic":"BRAVE"}'`. |

## Example

```bash
brave exec --extension ./extensions/workflows workflow:run draft_summary '{"topic":"BRAVE"}'
```

Status: unverified on a live BRAVE host. Covered by unit tests.

## Output

The command prints the run id, the final status, and the run directory.
A timed-out run prints status `timed_out`. Resume it with `workflow:resume`.
When Git is available, the output lists the files the run changed (`git changes:`).
When Git is missing or the folder is not a repository, the output prints a `warning:` line with the fix.
