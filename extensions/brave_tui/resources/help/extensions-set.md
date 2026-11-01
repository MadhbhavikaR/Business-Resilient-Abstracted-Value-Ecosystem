# /extension:set

## Synopsis

`/extension:set <name> <key> <value>`

## Description

Persists one extension setting override for a single key.

- `<name>` must be an installed extension name, or `general` for framework settings.
- `<key>` is the dotted settings key (for example `providers.copilot.client_id`).
- `<value>` is parsed as YAML, so booleans, numbers, lists, and objects are supported.
- The value type is validated against extension defaults when available.

If arguments are missing, the command returns:

`usage: /extension:set <name> <key> <value>`

## Example

`/extension:set auth providers.copilot.open_browser false`

`/extension:set general general.update.check.enabled false`

## See Also

[`/extension:settings`](extensions-settings.md), [`/extension:reset`](extensions-reset.md)
