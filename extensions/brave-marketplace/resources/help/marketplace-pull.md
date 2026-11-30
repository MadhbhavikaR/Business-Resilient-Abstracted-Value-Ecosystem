# /marketplace:pull

## Synopsis

`/marketplace:pull [source=<source-name>] [refresh=<true|false>] [install=<true|false>] [name=<extension-name>]`

## Inputs

| Name | Type | Required | Default | Choices |
|---|---|---|---|---|
| `source` | string | no | all sources | Any configured source name |
| `refresh` | boolean text | no | `true` | `true`, `false` |
| `install` | boolean text | no | `false` | `true`, `false` |
| `name` | string | no | none | Any catalog extension name |

## Valid combinations

| source | refresh | install | name | Result |
|---|---|---|---|---|
| any | any | false | omitted | Pulls and caches catalog only. |
| any | any | true | set | Pulls catalog and installs the named extension. |
| any | any | true | omitted | Invalid. |

## Invalid input

| Input | Error text | Fix |
|---|---|---|
| `install=true` and missing `name` (TUI form only) | `install=true requires name=<extension>. fix: set the extension name` | Pass both `install=true` and `name=<extension>`. |
| unknown source | `unknown source '<name>'. fix: use one of: <names>` | Use one configured source name. |
| bad boolean | `invalid boolean '<raw>' for <name>. fix: use one of: true, false` | Use `true` or `false`. |

## Capability callable

- Name: `brave_marketplace.catalog.pull`
- Payload keys:
  - `source` (string, optional)
  - `refresh` (boolean, optional, default `true`)
- Result keys:
  - `fetched_at` (string)
  - `count` (number)
  - `extensions` (list of extension metadata)

## Examples

- CLI: `brave exec --extension ./extensions/brave-marketplace marketplace:pull --refresh true`
- TUI: `/marketplace:pull source=official refresh=true install=true name=auth`
