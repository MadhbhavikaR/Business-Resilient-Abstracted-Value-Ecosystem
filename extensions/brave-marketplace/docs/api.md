# brave-marketplace API

## CLI commands

| Command | Inputs | Result |
|---|---|---|
| `marketplace:sources` | none | Lists configured source URLs and auth settings. |
| `marketplace:list` | `source`, `refresh` | Lists merged extensions from catalog cache or fresh pull. |
| `marketplace:pull` | `source`, `refresh`, `install`, `name` | Pulls catalog and optionally installs one extension. |
| `marketplace:install` | `name`, `refresh` | Installs one extension from `source` or `artifact_url`. |
| `marketplace:uninstall` | `name`, `mode` | Uninstalls with `keep-settings` or `purge`. |

## TUI slash commands

| Slash command | Notes |
|---|---|
| `/marketplace:sources` | Shows configured source table. |
| `/marketplace:list` | Accepts optional `source=<name>` and `refresh=<true|false>`. With no argument it opens a form, then a catalog table with an Install or Remove button per row. |
| `/marketplace:pull` | Accepts optional `source`, `refresh`, `install`, and `name`. With no argument it opens a form. |
| `/marketplace:install` | Accepts optional `name` and `refresh`. With no argument it opens a form. |
| `/marketplace:uninstall` | Accepts optional `name` and `mode`. With no argument it opens a form. |

The extension registers one slash-command completion provider.
It does not register a prefix completer because it does not use `prefix:value`
input.

## TUI form fields

| Command | Field | Kind | Required | Options |
|---|---|---|---|---|
| `/marketplace:list` | `source` | `dropdown` | no | Configured source names |
| `/marketplace:list` | `refresh` | `checkbox` | no | true, false |
| `/marketplace:pull` | `source` | `dropdown` | no | Configured source names |
| `/marketplace:pull` | `refresh` | `checkbox` | no | true, false |
| `/marketplace:pull` | `install` | `checkbox` | no | true, false |
| `/marketplace:pull` | `name` | `text` | no | Any extension name |
| `/marketplace:install` | `name` | `dropdown` | yes | Cached extension names |
| `/marketplace:install` | `refresh` | `checkbox` | no | true, false |
| `/marketplace:uninstall` | `name` | `dropdown` | yes | Cached extension names |
| `/marketplace:uninstall` | `mode` | `dropdown` | yes | keep-settings, purge |

## Workflow capabilities

| Capability | Payload keys | Result keys |
|---|---|---|
| `brave_marketplace.catalog.pull` | `source`, `refresh` | `fetched_at`, `count`, `extensions` |
| `brave_marketplace.extension.install` | `name`, `refresh` | `name`, `version`, `install_source`, `action` |
| `brave_marketplace.extension.uninstall` | `name`, `mode` | `name`, `mode`, `action` |

## Settings keys

| Key | Type | Default | Purpose |
|---|---|---|---|
| `catalog_sources.<name>.url` | string | required | Release index JSON URL. |
| `catalog_sources.<name>.kind` | string | `extensions` | `extensions` lists extension wheels. `framework` lists core and SDK wheels and is skipped by `pull`. |
| `catalog_sources.<name>.auth_provider` | string | `""` | Optional auth provider for source fetch. |
| `catalog_sources.<name>.auth_env` | string | `""` | Optional auth environment. |
| `catalog_cache_ttl_seconds` | integer | `900` | Cache freshness window. |
| `catalog_cache_file` | string | `marketplace/catalog-cache.json` | Cache file path. Relative paths resolve under `$BRAVE_HOME` (default `~/.brave`). |
| `download_directory` | string | `marketplace/downloads` | Download location for release artifacts. Relative paths resolve under `$BRAVE_HOME`. |
| `installed_registry_file` | string | `marketplace/installed.json` | Installed tracking file. Relative paths resolve under `$BRAVE_HOME`. |
| `command_options.bool_values` | list | `["true","false"]` | Allowed boolean option values. |
| `command_options.uninstall_modes` | list | `["keep-settings","purge"]` | Allowed uninstall modes. |
| `command_defaults.list.refresh` | string | `"false"` | Slash/CLI default for list refresh. |
| `command_defaults.pull.refresh` | string | `"true"` | Slash/CLI default for pull refresh. |
| `command_defaults.pull.install` | string | `"false"` | Slash/CLI default for pull install. |
| `command_defaults.install.refresh` | string | `"false"` | Slash/CLI default for install refresh. |
| `command_defaults.uninstall.mode` | string | `"keep-settings"` | Slash/CLI default uninstall mode. |
