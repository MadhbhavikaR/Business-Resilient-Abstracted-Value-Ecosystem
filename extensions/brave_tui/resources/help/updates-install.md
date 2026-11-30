# /updates:install

## Synopsis

`/updates:install cli [--tag <release-tag>]`

`/updates:install extension <name> <version>`

## Description

Runs manual update installation from notification actions.

- `cli` runs BRAVE's [install script](../../../../bin/install.sh). It tries the package index first, then the release catalogs `brave-framework.json` and `brave-marketplace.json` for the selected release tag (defaults to `latest`). Run the TUI from a BRAVE checkout that contains `bin/install.sh`. Without that file, the command stops with a message.
- `extension` installs the selected extension release through `/extension:install` using a `pypi:` source. `<name>` is `http-client`, `terminal`, `auth`, or `brave_tui`.

This command is intended for update notification actions and can also be run manually.

## See Also

[`/tui:notifications`](notifications.md), [`/extension:install`](extensions-install.md)
