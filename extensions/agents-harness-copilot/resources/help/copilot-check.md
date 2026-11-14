# copilot:check

Check that the `copilot` executable is on PATH.

## Inputs

This command has no inputs.

## Usage

```shell
brave exec --extension ./extensions/agents-harness-copilot copilot:check
```

## Results

| Case | Exit code | Output |
|------|-----------|--------|
| `copilot` is on PATH | 0 | `copilot: <full path>` |
| `copilot` is not on PATH | 1 | `harness executable not found: copilot` and `fix: install copilot and add it to PATH` |

## Notes

- The command does not run `copilot`. It only looks for the file.
- To install the runtime, use the helper script `bin/harness/brave-harness-copilot.sh`. Run it only with your consent. Read `check` and `install --yes` in its help.
- Status: unverified on a live host. Unit tests use a fake resolver.
