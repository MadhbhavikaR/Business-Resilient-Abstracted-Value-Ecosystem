# pi:check

Check that the `pi` executable is on PATH.

## Inputs

This command has no inputs.

## Usage

```shell
brave exec --extension ./extensions/agents-harness-pi pi:check
```

## Results

| Case | Exit code | Output |
|------|-----------|--------|
| `pi` is on PATH | 0 | `pi: <full path>` |
| `pi` is not on PATH | 1 | `harness executable not found: pi` and `fix: install pi and add it to PATH` |

## Notes

- The command does not run `pi`. It only looks for the file.
- Status: unverified on a live host. Unit tests use a fake executable. The pi RPC protocol shapes are unverified until a live trace is captured.
