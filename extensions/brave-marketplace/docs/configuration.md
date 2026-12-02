# Configure brave-marketplace

This page explains how to set catalog sources and local marketplace storage.

## Catalog sources

Configure sources under `extensions.brave-marketplace.catalog_sources`. Each source has a URL and a kind.

| Setting | Default | Purpose |
|---|---|---|
| `url` | required | URL of the catalog JSON file. |
| `kind` | `extensions` | `extensions` catalogs list installable extension wheels. `framework` catalogs list core and SDK wheels for the framework installer. |
| `auth_provider` | empty | Optional authentication provider for a private catalog. |
| `auth_env` | empty | Optional environment name for the authentication provider. |

The marketplace reads extension catalogs. It skips catalogs with kind `framework`. The framework installer reads the framework catalog.

## Local catalogs

When `bin/install.sh --git` installs from a local catalog file, it records the file path in `install-profile.json`. The marketplace reads recorded local catalogs as additional sources. Relative artifact paths resolve from the catalog directory.

## Storage settings

| Setting | Default | Purpose |
|---|---|---|
| `catalog_cache_ttl_seconds` | `900` | How long the catalog cache remains fresh. |
| `catalog_cache_file` | `marketplace/catalog-cache.json` | Catalog cache file. Relative paths resolve under `$BRAVE_HOME`. |
| `download_directory` | `marketplace/downloads` | Download folder. Relative paths resolve under `$BRAVE_HOME`. |
| `installed_registry_file` | `marketplace/installed.json` | Installed extension registry. Relative paths resolve under `$BRAVE_HOME`. |

## Command defaults

The `command_options` and `command_defaults` settings control allowed values and default command behavior. See the [API reference](./api.md) for the full key list.

## Related pages

- [Marketplace overview](./README.md)
- [Catalog format](./catalog-format.md)
- [Catalog security](./catalog-security.md)
- [API reference](./api.md)
