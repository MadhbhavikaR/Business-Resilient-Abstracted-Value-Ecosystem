# /marketplace:uninstall

## Synopsis

`/marketplace:uninstall [name=<extension-name>] [mode=<keep-settings|purge>]`

## Inputs

| Name | Type | Required | Default | Choices |
|---|---|---|---|---|
| `name` | string | yes | none | Installed extension name |
| `mode` | string | no | `keep-settings` | `keep-settings`, `purge` |

## Valid combinations

| name | mode | Result |
|---|---|---|
| set | keep-settings | Uninstalls extension source and keeps user settings. |
| set | purge | Uninstalls extension source and removes settings overrides. |

## Invalid input

| Input | Error text | Fix |
|---|---|---|
| missing `name` | `missing input 'name'. fix: set name=<value>` | Pass extension name. |
| untracked extension | `extension '<name>' is not tracked. fix: install it with marketplace:install first` | Install the extension first. |
| invalid `mode` | `mode must be keep-settings or purge. fix: set mode=keep-settings or mode=purge` | Pass one allowed mode. |

## Capability callable

- Name: `brave_marketplace.extension.uninstall`
- Payload keys:
  - `name` (string, required)
  - `mode` (string, optional, default `keep-settings`)
- Result keys:
  - `name` (string)
  - `mode` (string)
  - `action` (string)

## Examples

- CLI: `brave exec --extension ./extensions/brave-marketplace marketplace:uninstall --name auth --mode purge`
- TUI: `/marketplace:uninstall name=auth mode=keep-settings`
