# brave add

## Synopsis

`brave add <source>`

## Description

Records and validates an extension source for future BRAVE runs.

- Validates the source using BRAVE extension resolution rules.
- Appends the source to `~/.brave/extensions.sources` when it is not already present.
- Intended for CLI workflows outside the TUI.

Supported source styles include:

- `local:<path>`
- `pypi:<package>==<version>`
- `git:<repo>`
- `zip:<archive>`
- plain folder path

## See Also

[`/extension:install`](extensions-install.md), [`/extensions:list`](extensions-list.md)
