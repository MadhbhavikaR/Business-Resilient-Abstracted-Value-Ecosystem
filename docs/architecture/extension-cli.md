# Extension CLI reference

Scope: the `brave-core-sdk extension` commands. Use them to create, check, test, and package an extension. The code lives in `brave_core_sdk.extension_cli`.

## Run the CLI

The `brave-core-sdk` package installs the `brave-core-sdk` command. Every extension command starts with `extension`.

```text
brave-core-sdk extension init <directory>
brave-core-sdk extension validate [directory]
brave-core-sdk extension test [directory]
brave-core-sdk extension package [directory]
```

The `[directory]` argument is optional. When you omit it, the command uses the current folder.

When the `brave-core-sdk` command is not on `PATH`, run the same entry point with Python:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension validate my-extension
```

The examples in these docs use the `brave-core-sdk` name.

## Commands

### `init <directory>`

Creates a starter extension in `<directory>`.

- The target directory must not exist, or it must be empty. Otherwise the command exits with `1`.
- The command writes 19 files. It prints `created 19 files in <path>`.
- The command prints the next step and exits with `0`.

The starter folder has this layout:

- `extension.yaml`, `config.yaml`, `pyproject.toml`, `README.md`, and `.gitignore`.
- `src/<package>/` with the extension, CLI command, and service modules.
- `src/<package>_main_screen/` with the screen, controller, and model modules.
- `src/<package>_services/` with the default service module.
- `tests/` with a starter test file.
- `resources/help/README.md`.

### `validate [directory]`

Checks the extension in this order:

1. The `extension.yaml` manifest exists and parses. Duplicate keys are errors.
2. The manifest fields match the schema.
3. The `config.yaml` settings file is valid.
4. The `sdk` range is valid for the installed SDK.
5. The `entry_point` module and class exist.
6. The folder layout is valid. The help file `resources/help/README.md` is required.
7. The package namespace is valid.
8. The dependency declarations match the imports.
9. The source files have valid syntax and valid imports.

Each finding prints in this form:

```text
error: <file>: <field>: <message>
  fix: <what to change>
```

The result depends on the findings:

- When no error exists, the command prints `valid: <path> (<n> warning(s))` and exits with `0`.
- When an error exists, the command prints each finding, then `invalid: <n> error(s) in <path>`, and exits with `1`.

Example output for a folder that has no manifest:

```text
error: extension.yaml: -: no extension manifest found in <path>
  fix: Run 'brave-core-sdk extension init <dir>', or run this command inside an extension directory.
invalid: 1 error(s) in <path>
```

### `test [directory]`

Runs `pytest` on the `tests/` folder of the extension. The command also adds the extension `src` folder to the Python path.

- The command exits with the `pytest` exit code when tests run.
- The command exits with `1` when `tests/` does not exist.
- The command exits with `1` when `pytest` collects no test functions.
- The command exits with `1` when `pytest` is not installed.

### `package [directory]`

Validates the extension first. When validation passes, the command writes a zip archive:

```text
<directory>/dist/<name>-<version>.zip
```

For example, an extension named `greeter` with version `1.0.0` writes `dist/greeter-1.0.0.zip`. The command prints `packaged: <path>` and exits with `0`.

When validation fails, the command exits with `1`. It does not write the archive. Run `validate` to see the findings.

### `run [directory]`

The `run` command appears only when the host passes a run handler to the router. The standalone `brave-core-sdk` command does not pass one, so `run` is not listed.

When the command appears, it validates the extension first. When validation fails, it prints the errors and exits with `1`. Otherwise it calls the host handler with the extension root and the log level.

The `--log-level` option accepts `debug`, `info`, `warning`, `error`, or `critical`. The default is `warning`.

## Help

Run `--help` on a command to list its options:

```bash
brave-core-sdk extension validate --help
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | The command succeeded. |
| `1` | The command found an error. Examples are a validation error, a non-empty `init` target, a missing `tests/` folder, or a failed `run` check. |
| `2` | The command line is not valid. Examples are a first word other than `extension`, or an unknown subcommand. |
