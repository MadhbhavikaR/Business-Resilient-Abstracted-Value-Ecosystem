# /extension:remove

## Synopsis

`/extension:remove <name> [keep-settings|purge]`

## Description

Removes an extension from recorded sources and restarts the TUI.

- If mode is omitted, BRAVE asks you to choose `keep-settings` or `purge`.
- `keep-settings` removes the extension but preserves existing override values.
- `purge` removes the extension and clears all saved overrides for that extension.
- If the source was installed into managed storage, BRAVE also removes the matching folder under `~/.brave/extensions/<kind>/<source>`.

## See Also

[`/extensions:list`](extensions-list.md), [`/extension:disable`](extensions-disable.md), [`/reload`](reload.md)
