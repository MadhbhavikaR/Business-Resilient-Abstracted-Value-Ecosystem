# /marketplace:list

## Synopsis

`/marketplace:list [source=<source-name>] [refresh=<true|false>]`

## Inputs

| Name | Type | Required | Default | Choices |
|---|---|---|---|---|
| `source` | string | no | all sources | Any configured source name |
| `refresh` | boolean text | no | `false` | `true`, `false` |

## Valid combinations

| source | refresh | Result |
|---|---|---|
| omitted | false | Uses fresh cache or fetches all sources when cache is stale. |
| omitted | true | Fetches all sources and rewrites cache. |
| set | false | Fetches only the selected source. |
| set | true | Fetches only the selected source and rewrites cache. |

## Invalid input

| Input | Error text | Fix |
|---|---|---|
| `source` with unknown name | `unknown source '<name>'. fix: use one of: <names>` | Use one configured source name. |
| `refresh` not `true` or `false` | `invalid boolean '<raw>' for refresh. fix: use one of: true, false` | Pass `refresh=true` or `refresh=false`. |
| bad token | `invalid token '<token>'. fix: use name=value tokens only` | Use `name=value` format. |

## Form

With no arguments, the command opens a form. Choose a source and press List. The catalog opens as a table with these columns: name, description, version, source, and status.

The status button shows Install when the extension is not loaded. Press Install to load the extension. The button shows Remove when the extension is loaded. Press Remove to unload it.

The table checks the result of each action. A failed action shows its error under the table. Press Close or Esc to leave the table.

## Capability callable

- Name: `brave_marketplace.catalog.pull`
- Payload keys:
  - `source` (string, optional)
  - `refresh` (boolean, optional, default `false`)
- Result keys:
  - `fetched_at` (string)
  - `count` (number)
  - `extensions` (list of extension metadata)

## Examples

- CLI: `brave exec --extension ./extensions/brave-marketplace marketplace:list --source official --refresh true`
- TUI: `/marketplace:list source=official refresh=true`
