# /extension:reset

## Synopsis

`/extension:reset <name> <key>`

## Description

Clears one persisted extension setting override for a specific key.

- `<name>` must be an installed extension name, or `general` for framework settings.
- `<key>` is the dotted settings key to remove from overrides.
- If the key is not currently overridden, the command still succeeds and reports reset.

If arguments are missing, the command returns:

`usage: /extension:reset <name> <key>`

## Example

`/extension:reset auth providers.copilot.open_browser`

`/extension:reset general general.update.check.enabled`

## See Also

[`/extension:settings`](extensions-settings.md), [`/extension:set`](extensions-set.md)
