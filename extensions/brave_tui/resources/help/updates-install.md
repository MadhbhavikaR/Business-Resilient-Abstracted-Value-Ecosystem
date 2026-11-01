# /updates:install

## Synopsis

`/updates:install cli [--tag <release-tag>]`

`/updates:install extension <name> <version>`

## Description

Runs manual update installation from notification actions.

- `cli` runs BRAVE's [install script](../../../../bin/install.sh) for the selected release tag (defaults to `latest`).
- `extension` installs the selected extension release through `/extension:install` using a `pypi:` source.

This command is intended for update notification actions and can also be run manually.

## See Also

[`/tui:notifications`](notifications.md), [`/extension:install`](extensions-install.md)
