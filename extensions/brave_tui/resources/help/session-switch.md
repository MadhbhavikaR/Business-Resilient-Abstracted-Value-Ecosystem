# /session:switch

## Synopsis

`/session:switch <id, name, or unique id prefix>`

## Description

Saves the active session, then loads the session you name. The transcript, command history, and each extension's saved state return to the saved values.

- Needs an unlocked master key.

## Example

```text
/session:switch project-review
```

## See Also

[`/session:list`](session-list.md), [`/session:new`](session-new.md)
