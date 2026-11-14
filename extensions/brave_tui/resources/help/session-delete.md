# /session:delete

## Synopsis

`/session:delete <id, name, or unique id prefix> confirm`

## Description

Deletes a session and its saved content. The word `confirm` is required. Without it, the command shows the usage line and deletes nothing.

Needs an unlocked secret store.

## Example

```text
/session:delete project-review confirm
```

## See Also

[`/session:list`](session-list.md)
