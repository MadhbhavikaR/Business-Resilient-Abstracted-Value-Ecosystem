# brave-marketplace

The marketplace extension reads release catalogs and lists available extensions. It supports listing, installing, and removing extensions through the command line and terminal interface.

## Documentation

- [Developer overview](./docs/README.md)
- [Catalog format](./docs/catalog-format.md)
- [Catalog security](./docs/catalog-security.md)
- [Configuration](./docs/configuration.md)
- [API reference](./docs/api.md)
- [User help](./resources/help/README.md)

## Commands

```shell
brave-core-sdk extension validate
brave-core-sdk extension test
brave extension run
brave-core-sdk extension package
```

## Headless CLI

Run extension commands without the terminal interface:

```shell
brave exec --extension . --list
brave exec --extension . marketplace:sources
brave exec --extension . marketplace:list --refresh true
brave exec --extension . marketplace:install --name auth
brave exec --extension . marketplace:uninstall --name auth --mode keep-settings
```

## Layout

- `extension.yaml`: extension manifest.
- `config.yaml`: default settings and their descriptions.
- `src/brave_marketplace/`: extension code.
- `src/brave_marketplace_services/`: marketplace service logic.
- `tests/`: automated tests.
- `resources/help/`: help pages shown to users.
