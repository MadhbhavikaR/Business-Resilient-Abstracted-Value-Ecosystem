# Quick start

This guide shows how to run BRAVE from a repository checkout and create a starter extension.

## Requirements

- Python 3.13 or later.
- [uv](https://docs.astral.sh/uv/getting-started/installation/).
- A checkout of the BRAVE repository.

Install the project dependencies:

```bash
uv sync --system-certs
```

## Start BRAVE

Start the terminal interface with the foundational extensions:

```bash
./bin/brave.sh
```

To start the command-line host without the terminal interface, run:

```bash
./bin/brave-cli.sh
```

## Run an example command

List the commands provided by the minimal example extension:

```bash
uv run --system-certs brave exec --extension examples/extensions/minimal-extension --list
```

Run a command from the list:

```bash
uv run --system-certs brave exec --extension examples/extensions/minimal-extension <command-name>
```

Replace `<command-name>` with a command shown by the list operation.

The command returns:

- `0` when the command succeeds.
- `1` when the command runs and fails.
- `2` when the command input is invalid.

A headless run that uses the secret store needs a master key. Set the key in the environment:

```bash
export BRAVE_MASTER_KEY='<your master key>'
export BRAVE_MASTER_KEY_MODE=env
```

Do not commit the master key to source control. See [Core secrets](./architecture/core-secrets.md).

## Create an extension

Create a starter extension named `hello`:

```bash
uv run --system-certs brave-core-sdk extension init hello
```

Validate the extension:

```bash
uv run --system-certs brave-core-sdk extension validate hello
```

Run its tests:

```bash
uv run --system-certs brave-core-sdk extension test hello
```

Read the generated `hello/README.md` and `hello/resources/help/README.md` to understand the starter project.

## Continue learning

- [Extension development guide](./architecture/extension-guide.md)
- [Extension CLI reference](./architecture/extension-cli.md)
- [Extension manifest and layout](./architecture/core-extensions.md)
- [First-party extensions](../extensions/README.md)
