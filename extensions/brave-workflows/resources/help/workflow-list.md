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
brave exec --extension ./extensions/brave-workflows workflow:list
```

## Output

One workflow id per line. Declared workflows appear as `<extension>:<id>`.
