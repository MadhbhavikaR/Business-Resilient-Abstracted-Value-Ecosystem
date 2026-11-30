# /marketplace:sources

## Synopsis

`/marketplace:sources`

## Inputs

This command has no input.

## Valid combinations

| Case | Result |
|---|---|
| No argument | Shows each configured source name, URL, and auth provider. |

## Invalid input

| Input | Error text | Fix |
|---|---|---|
| Any argument (TUI form) | `marketplace:sources takes no arguments. fix: run /marketplace:sources` | Run the command with no argument. |

## Capability callable

This command has no workflow capability callable.

## Examples

- CLI: `brave exec --extension ./extensions/brave-marketplace marketplace:sources`
- TUI: `/marketplace:sources`
