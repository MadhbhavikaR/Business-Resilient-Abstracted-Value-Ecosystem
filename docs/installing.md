# Install BRAVE

This guide explains how to install BRAVE from a published release.

## Before you start

Install Python 3.13 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/). The installer uses curl to find the latest GitHub release.

The installer creates an isolated Python environment under `$BRAVE_HOME`. The default location is `~/.brave`.

## Install the latest release

Run:

```bash
curl -LsSf https://raw.githubusercontent.com/MadhbhavikaR/Business-Resilient-Abstracted-Value-Ecosystem/main/bin/install.sh | bash
```

The installer selects the newest published release that contains both `brave-framework.json` and `brave-marketplace.json`. It downloads the framework catalog first. It checks catalog signatures and wheel checksums before installation.

## Select a release

Set `BRAVE_RELEASE_TAG` to pin one release:

```bash
BRAVE_RELEASE_TAG=v1.2.3.1764547200 ./bin/install.sh
```

New release tags use `vMAJOR.MINOR.PATCH.EPOCH`. The final component is a Unix timestamp in seconds. See [Publish a BRAVE release](./releases.md).

## Select an installation source

| Option | Purpose |
|---|---|
| No source option | Use the latest published release with both catalogs. |
| `--git <catalog-url>` | Install from a release catalog. Repeat for both catalogs. |
| `--pypi` | Install from the Python package index. |
| `--local <directory>` | Install from wheel files in one directory. This option is exclusive. |

Examples:

```bash
./bin/install.sh
./bin/install.sh --git <framework-catalog-url> --git <marketplace-catalog-url>
./bin/install.sh --pypi
./bin/install.sh --local ./output
```

## Non-interactive installation

Set the install choices with flags:

```bash
./bin/install.sh --agentic no --non-interactive
```

Use `--agentic yes` to install agentic support. Add `--harness copilot` to install the Copilot add-on. The installer does not download the Copilot runtime in non-interactive mode.

## Install from a repository checkout

For development, run:

```bash
uv sync --system-certs
./bin/brave.sh
```

Start the command-line host without the TUI with `./bin/brave-cli.sh`.

## Remove BRAVE

Run `./bin/uninstall.sh`.

## Related guides

- [Release process](./releases.md)
- [Quick start](./quick-start.md)
- [Configuration](./architecture/core-config.md)
- [Secret storage](./architecture/core-secrets.md)
