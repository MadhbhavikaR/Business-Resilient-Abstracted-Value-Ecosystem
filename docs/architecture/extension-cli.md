# Extension CLI reference

The extension CLI helps you create, check, test, and package an extension. Its package is `brave_core_sdk.extension_cli`.

## Run the CLI

The CLI has one entry point. Its name is `brave-core-sdk`. Every command starts with `extension`.

```text
brave-core-sdk extension init <directory>
brave-core-sdk extension validate [directory]
brave-core-sdk extension test [directory]
brave-core-sdk extension package [directory]
```

The `[directory]` argument is optional. When you omit it, the command uses the current folder.

In a repository checkout, the `brave-core-sdk` script can be missing from the environment. Run the same CLI with this form. Replace the last part with the command you need:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension validate my-extension
```

All examples in these docs use the `brave-core-sdk` name. Use the `uv run` form when the script is missing.

## Commands

### `init <directory>`

Creates a starter extension in `<directory>`. The command writes 11 files.

- It prints `created 11 files in <path>`.
- It exits with `0` on success.
- It exits with `1` when the directory exists and is not empty.

The starter files are listed in [quick-start.md](../quick-start.md).

### `validate [directory]`

Checks the extension. It checks:

- The `extension.yaml` manifest and its fields.
- The `sdk` range and the SDK version.
- The `entry_point` value.
- The `config.yaml` settings schema.
- The folder layout and the help file.
- The dependency declarations.

The result depends on the findings:

- When no error exists, the command prints `valid: <path> (<n> warning(s))` and exits with `0`.
- When an error exists, the command prints each finding and exits with `1`.

Each error has a `fix:` line. Read the `fix:` line first. It tells you the change to make.

Example of an error, from a folder that has no `pyproject.toml`:

```text
error: pyproject.toml: -: pyproject.toml is missing
  fix: Create pyproject.toml with a [project] table. List each third-party import in its dependencies.
```

### `test [directory]`

Runs the tests in the `tests/` folder of the extension. The command exits with the result of the test run. It exits with `0` when all tests pass.

### `package [directory]`

Validates the extension. When validation passes, the command writes a zip file:

```text
<directory>/dist/<name>-<version>.zip
```

For example, the `greeter` extension with version `1.0.0` writes `greeter/dist/greeter-1.0.0.zip`. The command prints `packaged: <path>` and exits with `0`.

When validation fails, the command prints the same findings as `validate` and does not write the zip file.

### `run [directory]`

The `run` command appears only when a host gives the CLI a run handler. A standalone SDK install does not give that handler. Use `brave exec` to run commands instead. See [engine.md](./engine.md).

When the command appears, it validates the extension first. It stops with exit code `1` on errors. It accepts `--log-level` with one of `debug`, `info`, `warning`, `error`, or `critical`. The default is `warning`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | The command succeeded. |
| `1` | The command ran and found an error. This includes validation errors, a non-empty `init` target, and a failed run. |
| `2` | The command line is not valid. For example, the first word is not `extension`, or the command name is unknown. |

## Help

Run `--help` to list the options of a command:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension validate --help
```

## Not verified on a live host

- The `run` command. This path needs a host that gives a run handler.
- The `--help` output. The text comes from the code, but the output was not run.
- Whether the `brave-core-sdk` script runs after you install the `brave-core-sdk` package. Only the `uv run` form was run in a checkout.
