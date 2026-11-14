# /session:cancel

## Synopsis

`/session:cancel`

Alias:
- `/cancel`

## Description

Cancels the workflow that belongs to the current session.

- If a workflow is running, it stops before its next step. A step that is already running finishes first.
- If a workflow is saved from an earlier run (for example after a restart), the saved state is cleared and the session unlocks.
- The bottom panel and workspace are cleared.

The master-key lock is not changed by this command.

## See Also

[`/session:retry`](session-retry.md), [`/session:list`](session-list.md), [`/session:switch`](session-switch.md)
