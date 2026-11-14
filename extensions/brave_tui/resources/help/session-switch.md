# /session:switch

## Synopsis

`/session:switch <id, name, or unique id prefix>`

## Description

Saves the active session, then loads the session you name. The transcript, command history, and each extension's saved state (for example the shell folder and environment) return to the saved values.

- If the saved folder no longer exists, BRAVE keeps the current folder and shows a notice.
- Needs an unlocked secret store.

## Example

```text
/session:switch project-review
```

## See Also

[`/session:list`](session-list.md), [`/session:new`](session-new.md)
