# workflow:list

List the Serverless agentic workflows in the `workflows_dir` setting.

## Inputs

None.

## Valid combinations

| Workflows in `workflows_dir` | Result | Exit code |
|------------------------------|--------|-----------|
| one or more | Prints one workflow id per line. | 0 |
| none | Prints `(no workflows)`. | 0 |

## Invalid inputs

None. The command takes no inputs.

## Example

```bash
brave exec --extension ./extensions/workflows workflow:list
```

Status: unverified on a live BRAVE host. Covered by unit tests.

## Output

One workflow id per line.
