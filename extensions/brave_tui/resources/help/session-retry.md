# /session:retry

## Synopsis

`/session:retry`

Alias:
- `/retry`

## Description

Re-runs the command that started the current session's saved workflow, from its first step.

- The saved workflow state is cleared before the command runs.
- Retry does not resume at the failed step. Each step runs again from the start.
- Retry is refused while a workflow is still running. Use `/session:cancel` first.

## See Also

[`/session:cancel`](session-cancel.md), [`/session:list`](session-list.md)
