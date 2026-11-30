# /marketplace:install

## Synopsis

`/marketplace:install [name=<extension-name>] [refresh=<true|false>]`

## Inputs

| Name | Type | Required | Default | Choices |
|---|---|---|---|---|
| `name` | string | yes | none | Any catalog extension name |
| `refresh` | boolean text | no | `false` | `true`, `false` |

## Valid combinations

| name | refresh | Result |
|---|---|---|
| set | false | Installs from cache or refreshes stale cache first. |
| set | true | Pulls latest catalog and installs extension. |

## Invalid input

| Input | Error text | Fix |
|---|---|---|
| missing `name` | `missing input 'name'. fix: set name=<value>` | Pass extension name. |
| unknown extension | `unknown extension '<name>'. fix: run marketplace:list and pick a listed extension` | List catalog and choose a valid name. |
| invalid `refresh` | `invalid boolean '<value>' for refresh. fix: use one of: true, false` | Pass `refresh=true` or `refresh=false`. |
| no install source and no artifact URL | `extension '<name>' has no install source. fix: set 'source' or 'artifact_url' in catalog` | Fix catalog JSON entry. |

## Capability callable

- Name: `brave_marketplace.extension.install`
- Payload keys:
  - `name` (string, required)
  - `refresh` (boolean, optional, default `false`)
- Result keys:
  - `name` (string)
  - `version` (string)
  - `install_source` (string)
  - `action` (string)

## Examples

- CLI: `brave exec --extension ./extensions/brave-marketplace marketplace:install --name auth --refresh true`
- TUI: `/marketplace:install name=auth refresh=true`
