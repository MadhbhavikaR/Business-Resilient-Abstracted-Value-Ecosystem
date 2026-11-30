# brave-marketplace

Marketplace extension manager for BRAVE.

## Manuals

- [Overview](../../README.md): extension overview and local development.
- [marketplace:sources](marketplace-sources.md): list configured index sources.
- [marketplace:list](marketplace-list.md): list available extensions from catalog.
- [marketplace:pull](marketplace-pull.md): refresh catalog cache and optional install.
- [marketplace:install](marketplace-install.md): install one extension from catalog.
- [marketplace:uninstall](marketplace-uninstall.md): uninstall one extension with keep or purge mode.

## Usage

Run the headless command from a terminal:

```shell
brave exec --extension . marketplace:list --refresh true
```
