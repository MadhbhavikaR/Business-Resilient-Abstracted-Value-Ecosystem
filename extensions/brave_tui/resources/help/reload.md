# /reload

## Synopsis

`/reload confirm`

## Description

Reloads extension manifests from recorded sources, then restarts the entire TUI session so extension and runtime changes are applied consistently.

- Shows a warning unless you pass `confirm`.
- If runtime workers are active, reload is queued and starts when processing completes.
- Progress and completion messages are shown in the footer status area.
- When reload completes, the TUI restarts automatically.

## See Also

[`/extension:install`](extensions-install.md), [`/extensions:list`](extensions-list.md)
