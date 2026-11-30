# /extension:install

## Synopsis

`/extension:install <local:path|git:url|pypi:package>`

## Description

Installs and validates an extension source into managed BRAVE home storage and hot-loads it into the active TUI session.

For committed extension manifests, prefer dependency sources that use `pypi:` or `git:`; reserve `local:` (including local `.zip`/`.whl`) for local development/testing workflows.

- Local paths and `.zip`/`.whl` files are installed under `~/.brave/extensions/local/<source>`.
- A `.whl` file is also installed into the managed venv (`~/.brave/.venv`) with `uv`, with its missing third-party dependencies. Its packages import only from that venv.
- Git sources are cloned into `~/.brave/extensions/git/<repo>`.
- A Git repository with multiple extensions can select one nested folder with `git:<url>#<relative/folder>`; only that folder is installed.
- Installed sources are persisted in `~/.brave/extensions.sources` as managed `local:` paths for runtime reloads.
- Recorded managed sources are reloaded automatically on restart once TUI command services are available.
- If processing is active, reload is queued until workers finish.

## See Also

[`/extensions:list`](extensions-list.md), [`brave add <source>`](brave-add.md)
