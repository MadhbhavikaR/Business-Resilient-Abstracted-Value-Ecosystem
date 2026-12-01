# Extension development guide

This guide takes you from a new extension folder to a tested package. It introduces the main files and links to the detailed references.

## 1. Create a starter project

Run:

```bash
brave-core-sdk extension init hello-ext
```

The command creates a starter extension in `hello-ext/`. The target folder must be new or empty.

If the command is not on your PATH, run it inside the BRAVE repository:

```bash
uv run --system-certs brave-core-sdk extension init hello-ext
```

The starter project includes a manifest, settings, Python package, command, tests, and user help page.

## 2. Understand the extension files

| File or folder | Purpose |
|---|---|
| `extension.yaml` | Names the extension, its version, entry point, and services. |
| `config.yaml` | Defines default settings and their descriptions. |
| `pyproject.toml` | Declares Python package metadata and third-party dependencies. |
| `src/` | Contains the extension's Python code. |
| `workflows/` | Contains workflow definitions, when the extension provides them. |
| `tests/` | Contains automated tests. |
| `docs/` | Explains the extension design and public interface. |
| `resources/help/` | Contains help pages for people who use the extension. |

See [Extension manifest and layout](./core-extensions.md) for every supported manifest field.

## 3. Implement the extension

The entry-point class extends `ExtensionContract` from `brave_core_sdk`.

The host calls these methods during the extension lifecycle:

| Method | When the host calls it |
|---|---|
| `on_initialize(config)` | When the host provides the extension settings. |
| `on_activate()` | When the host activates the extension. |
| `provide_services(context)` | When the extension provides services to other extensions. |
| `run(context)` | When the host runs the extension. |
| `on_stop()` | When the host stops the extension. |

Implement only the methods that the extension needs. See the [Core SDK reference](./brave-core-sdk-reference.md) for method signatures.

## 4. Add a command

Return `CliCommand` objects from `cli_commands(config)`. Each command has a name, a summary, a handler, and its input parameters.

A command handler receives a dictionary of input values. Return a `CliResult` instead of printing the result.

Run a command through the host:

```bash
brave exec --extension ./hello-ext <command-name>
```

Use the [Extension CLI reference](./extension-cli.md) for the create, validate, test, and package commands.

## 5. Add settings

Put default values in `config.yaml`. Give each setting a description in `settings_schema.descriptions`.

The host combines extension defaults, config files, the BRAVE home config, environment variables, and command-line overrides. A higher-priority source replaces a lower-priority value.

See [Core configuration](./core-config.md) for the priority order. Store passwords and tokens in the [encrypted secret store](./core-secrets.md), not in `config.yaml`.

## 6. Add a terminal interface

An extension with a terminal interface uses the public `brave_tui_sdk` package. Read the [TUI SDK reference](./tui-sdk-reference.md) and [component catalogue](./tui-component-catalog.md).

An extension must keep its headless CLI usable when the terminal interface is not available. A CLI-only extension does not need a terminal interface.

## 7. Add a workflow

Place workflow definitions in the extension's `workflows/` folder. Declare each file in the `workflows` list in `extension.yaml`.

Use the Serverless Workflow format supported by BRAVE. See [Core workflow](./core-workflow.md) and the [workflow example](../../examples/extensions/workflow-dsl-demo/).

## 8. Validate, test, and package

Run these commands from the extension's parent folder:

```bash
brave-core-sdk extension validate hello-ext
brave-core-sdk extension test hello-ext
brave-core-sdk extension package hello-ext
```

Run the commands with `uv run --system-certs` when the BRAVE tools are installed in the repository environment.

The validator checks the manifest, settings, entry point, folder layout, and dependency declarations. The test command runs the extension's tests. The package command validates the extension before it creates the archive.

## Related references

- [Extension authoring rules](./extension-authoring-rules.md)
- [Manifest and layout](./core-extensions.md)
- [Extension CLI](./extension-cli.md)
- [Core SDK reference](./brave-core-sdk-reference.md)
- [Repository architecture](./repository-architecture.md)
