# Quick start

This page shows how to run BRAVE from a repository checkout. It also shows how to make your first extension.

## Requirements

- Python 3.11 or later.
- The `uv` tool. Install it from the uv project documentation.
- A checkout of the BRAVE repository.

## 1. Run a command through the host

Run this command from the repository folder. It lists the commands of the example extension:

```bash
uv run --system-certs brave exec --extension examples/extensions/minimal-extension --list
```

The command prints the command names. Run one command by name:

```bash
uv run --system-certs brave exec --extension examples/extensions/minimal-extension <command-name>
```

Replace `<command-name>` with a name from the list.

`brave exec` exits with:

- `0` when the command succeeds.
- `1` when the command fails.
- `2` when the input is not valid.

In a shell without a terminal, `brave exec` needs a master key. Set the key with `BRAVE_MASTER_KEY` and `BRAVE_MASTER_KEY_MODE=env`, or pass `--master-key-mode managed`:

```bash
export BRAVE_MASTER_KEY='<your master key>'
export BRAVE_MASTER_KEY_MODE=env
```

## 2. Create an extension

Run this command. It creates a starter extension in a new folder named `hello`:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension init hello
```

The command creates 19 files in `hello/`:

- `extension.yaml`, `config.yaml`, `pyproject.toml`, `README.md`, `.gitignore`
- `resources/help/README.md`
- `src/hello/__init__.py`, `src/hello/hello_ext.py`, `src/hello/hello_cli_commands.py`
- `src/hello_main_screen/__init__.py`, `src/hello_main_screen/hello_main_screen_cli.py`, `src/hello_main_screen/hello_main_screen_controller.py`, `src/hello_main_screen/hello_main_screen_model.py`, `src/hello_main_screen/hello_main_screen.bsml`, `src/hello_main_screen/hello_main_screen.tcss`
- `src/hello_services/__init__.py`, `src/hello_services/hello_default_service.py`
- `tests/__init__.py`, `tests/test_hello.py`

The command prints `next: cd hello && brave-core-sdk extension validate`. In a repository checkout, use the `uv run` form in step 3 instead.

## 3. Check the extension

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension validate hello
```

The command prints `valid:` when the extension passes. It prints `invalid:` with the error count when the extension fails.

## 4. Run the starter command

```bash
uv run --system-certs brave exec --extension hello --list
```

The output lists the command that the starter extension provides.

## 5. Read the full guide

Read [architecture/extension-guide.md](./architecture/extension-guide.md) for the full build steps.
