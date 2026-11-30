# Extension guide

This page shows how to build a BRAVE extension from the scaffold. It covers the contract hooks, CLI commands, and workflow files.

## 1. Scaffold an extension

Run `init` with the new directory:

```bash
brave-core-sdk init hello-ext
```

The command writes 19 files into `hello-ext/`. It fails with exit code 1 when the target folder is not empty.

The scaffold adds a headless `hello` command. Run it with the `brave` CLI:

```bash
brave exec --extension ./hello-ext hello --who Ada
brave exec --list
```

Run `brave exec --list` to list every registered command. Add `--json` to print output as JSON.

For the full command reference, see [extension-cli.md](extension-cli.md).

## 2. Read the manifest

The manifest is `extension.yaml`. The validator also accepts `extension.yml` and `extension.json`.

Field names, types, and defaults are in [core-extensions.md](core-extensions.md). Required fields are `name` and `entry_point`. The schema rejects unknown top-level keys.

Run `brave-core-sdk validate` after each manifest change.

## 3. Write the contract

The entry point class extends `ExtensionContract`. It is in `brave_core_sdk/extension.py`. Override only the hooks your extension needs.

| Hook | Signature | Purpose |
|---|---|---|
| `on_initialize` | `on_initialize(self, config: object \| None = None) -> None` | Runs when the host initializes the extension. |
| `on_activate` | `on_activate(self) -> None` | Runs when the host activates the extension. |
| `on_stop` | `on_stop(self) -> None` | Runs when the host stops the extension. |
| `run` | `run(self, context: object) -> list[Output]` | Runs the extension for a host request. |
| `provide_services` | `provide_services(self, context: object) -> dict[str, object]` | Returns named services. |
| `cli_commands` | `cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]` | Returns headless CLI commands. |
| `cli_contract` | property returning `CliExtensionContract` | Returns the CLI contract for the extension. |

The scaffold entry point file is `src/<package>/<package>_ext.py`. It overrides `__init__` and `cli_commands`.

## 4. Declare a CLI command

The scaffold command file is `src/<package>/<package>_cli_commands.py`. It builds each command with `CliCommand`.

- `name` must not be empty. It must not contain `/` or spaces.
- `summary` must not be empty.
- The handler receives a `dict[str, str]` of inputs. It returns a `CliResult`.
- `CliParameter` sets `name`, `description`, `required`, `default`, `positional`, and `choices`.

`CliResult` sets `text`, `data`, and `exit_code`. The default `exit_code` is `0`.

The scaffold defines the `hello` command with one parameter, `who`. Its default value is `world`.

## 5. Add settings

Put default settings in `config.yaml`. Each default needs a description. The validator matches each key to an exact or regex description entry. Stale entries are errors.

Secret keys must match this pattern at the leaf: `(password|passwd|secret|token|api_?key|private_?key)$`.

For layering, precedence, and the host API, see [core-config.md](core-config.md) and [core-secrets.md](core-secrets.md).

## 6. Validate and package

Run the validator on the extension directory:

```bash
brave-core-sdk validate hello-ext
```

Each error prints as `error: <file>: <field>: <message>` with a `fix:` line. Fix each error.

Run the packager after validation passes:

```bash
brave-core-sdk package hello-ext
```

The command writes `dist/<name>-<version>.zip`. It fails with exit code 1 when validation fails.

Run the rules checklist in [extension-authoring-rules.md](extension-authoring-rules.md) before you merge.

## 7. Add workflows

Put workflow files in a `workflows/` folder. The example at `examples/extensions/workflow-dsl-demo/` uses this layout.

Each workflow file uses the `specVersion` document shape. The file declares:

- `functions`: each entry sets `name` and `operation`. The operation is one of `brave://capability/<service>:<method>`, `brave://command`, `brave://harness/invoke`, or `brave://validate/json-schema`.
- `start` and `states`: each state uses `type: operation` and `functionRef`.

For a `brave://command` operation, `functionRef.arguments` sets `command` and optional `arguments`. The command must be registered by a started extension. The run fails when the command is not registered.

For the run engine, input merge order, and run folders, see [core-workflow.md](core-workflow.md) and [engine.md](engine.md).

Declared workflows get ids in the form `<extension>:<id>`.

## Related pages

- [core-extensions.md](core-extensions.md): manifest fields.
- [core-config.md](core-config.md): config layers.
- [core-secrets.md](core-secrets.md): secrets.
- [core-workflow.md](core-workflow.md): workflow engine.
- [extension-cli.md](extension-cli.md): SDK commands.
- [extension-authoring-rules.md](extension-authoring-rules.md): rules checklist.
