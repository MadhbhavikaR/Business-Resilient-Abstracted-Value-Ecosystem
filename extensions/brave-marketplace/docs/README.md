# brave-marketplace

The `brave-marketplace` extension reads release catalogs and manages extension installation and removal.

## Start here

- [Catalog format](./catalog-format.md): JSON fields and release catalog files.
- [Catalog security](./catalog-security.md): signature and wheel checksum checks.
- [Configuration](./configuration.md): catalog sources, authentication, and local storage.
- [API reference](./api.md): commands, form fields, service capabilities, and settings.
- [User help](../resources/help/README.md): list, refresh, install, and remove extensions.

## How catalogs work

The marketplace reads configured extension catalogs and combines their entries into one list. Each entry identifies an extension and a version.

When two catalogs list the same extension name and version, the marketplace uses the entry with the newer epoch. Different versions remain separate entries.

The framework installer uses `brave-framework.json` for core and SDK wheels. The marketplace uses `brave-marketplace.json` for extension wheels.

## Related documentation

- [Install BRAVE](../../../docs/installing.md)
- [Release process](../../../docs/releases.md)
- [First-party extensions](../../README.md)
