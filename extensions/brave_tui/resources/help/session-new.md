# /session:new

## Synopsis

`/session:new [name]`

## Description

Saves the active session, then starts an empty session in the current shell folder.

- `name` is optional. When you omit it, BRAVE creates a name such as `session-a1b2c3`.
- Names must be unique.
- Needs an unlocked secret store.

## Example

```text
/session:new project-review
```

## See Also

[`/session:switch`](session-switch.md), [`/session:list`](session-list.md)
