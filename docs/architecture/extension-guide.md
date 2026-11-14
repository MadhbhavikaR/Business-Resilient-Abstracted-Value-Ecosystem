# Extension guide

This page shows how to build a BRAVE extension from start to finish.
Read this page first. Then read [extension-authoring-rules.md](./extension-authoring-rules.md) before you publish an extension.

## Summary

A BRAVE extension is a folder. The folder contains:

- an `extension.yaml` manifest,
- a `config.yaml` file with default settings,
- a Python package under `src/`,
- a `resources/help/README.md` file,
- tests under `tests/`.

BRAVE reads the manifest. BRAVE creates one object from the entry point. BRAVE calls the lifecycle hooks of that object in a fixed order.

## Before you start

You need:

- Python 3.11 or later.
- The `brave-core-sdk` package. It provides the public classes that your code imports.
- A BRAVE host. The host runs extensions with the `brave` command.

Your extension imports only from `brave_core_sdk`. Do not import from `brave` or from other extensions.

## 1. Create the folder

Run this command. It creates a complete starter extension:

```bash
brave-core-sdk extension init my-ext
```

The command creates these files:

```text
my-ext/
  .gitignore
  README.md
  config.yaml
  extension.yaml
  pyproject.toml
  resources/help/README.md
  src/my_ext/__init__.py
  src/my_ext/extension.py
  src/my_ext/hello_cli.py
  tests/__init__.py
  tests/test_my_ext.py
```

The name `my-ext` is the folder name. The package name is `my_ext`. The package name uses underscores.

If `brave-core-sdk` is not on your PATH, run the same command as a Python module. Use the `python` that has `brave-core-sdk` installed:

```bash
python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension init my-ext
```

The rest of this guide uses the `brave-core-sdk` form.

The next sections build a new extension named `greeter`. You can use the starter folder instead. The starter folder does the same job with the `hello` command.

## 2. Folder layout of the greeter extension

```text
greeter/
  extension.yaml
  config.yaml
  pyproject.toml
  resources/help/README.md
  src/greeter/__init__.py
  src/greeter/extension.py
  src/greeter/greeter_service.py
  tests/__init__.py
  tests/test_greeter.py
```

Create these folders before you create the files:

```bash
mkdir -p greeter/resources/help greeter/src/greeter greeter/tests
```

Each file has one job:

| Path | Job |
| --- | --- |
| `extension.yaml` | Declares the extension to BRAVE. |
| `config.yaml` | Sets default values for settings and describes each one. |
| `pyproject.toml` | Describes the Python package. Lists the third-party packages that the code imports. |
| `src/<package>/` | Holds the Python code. BRAVE adds `src/` to the import path. |
| `resources/help/README.md` | Holds the help text for the extension. Every extension must include this file. |
| `tests/` | Holds the tests. `brave-core-sdk extension test` runs them. |

## 3. The manifest: extension.yaml

Create `greeter/extension.yaml` with this content:

```yaml
name: greeter
version: "1.0.0"
description: "Greeting service and command."
entry_point: greeter.extension:GreeterExtension
sdk: ">=0.1,<0.2"
capabilities:
  - greeter.service
```

The table lists every field. The types use YAML names.

| Field | Type | Required | Default | Rule |
| --- | --- | --- | --- | --- |
| `name` | string | yes | none | Lowercase letters, digits, `_`, and `-`. Must start with a letter. Must match the `name` of the Python class. |
| `entry_point` | string | yes | none | `module:ClassName`. The module is a dotted path from `src/`. The class must extend `ExtensionContract`. |
| `version` | string | no | `"0.1.0"` | Three-part version, quoted. For example `"1.0.0"`. |
| `description` | string | no | `""` | One line that explains the extension. |
| `sdk` | string | yes for `extension validate` | none | A version range for `brave-core-sdk`. Use `">=0.1,<0.2"` for SDK 0.1.x. |
| `dependencies` | list | no | `[]` | Other extensions this extension uses. See the next table. |
| `capabilities` | list of strings | no | `[]` | Service names that this extension provides. |
| `required_capabilities` | list of strings | no | `[]` | Service names that this extension needs before it starts. |
| `input_types` | list of strings | no | `[]` | Names of input message types that this extension accepts. |
| `output_types` | list of strings | no | `[]` | Names of output message types that this extension publishes. |
| `constraints` | mapping | no | `{}` | Free-form mapping. The host reads no key from it in the code checked. Its effect is not verified on a live host. |
| `import_paths` | list of strings | no | `[]` | Extra folders for imports. Each path is relative to the extension folder. |

The manifest rejects unknown keys. A typo in a key name causes an error.

Dependencies use one of two forms:

```yaml
dependencies:
  - "http-client==0.1.0"
  - name: http-client
    version: "0.1.0"
    source: "pypi:brave-extension-http-client"
```

A `source` value starts with one of these schemes: `local`, `git`, `pypi`, or `zip`. Put Python packages from PyPI in `pyproject.toml`, not in `dependencies`.

## 4. Settings: config.yaml

Create `greeter/config.yaml` with this content:

```yaml
# Default settings for the greeter extension.
greeting: Hello

settings_schema:
  descriptions:
    exact:
      greeting: The word that comes before the name.
    regex: {}
```

The top-level keys, except `settings_schema`, are the default values. BRAVE stores these values under the key `extensions.greeter`. Your code reads them from its own section.

The `settings_schema` block is mandatory. It must describe every default. Each key under `exact` is the dotted name of one default. For example, a nested default `ui.width` uses the key `ui.width`. Use `regex` for a pattern that matches several defaults. Write `regex: {}` when you need no pattern. `extension validate` fails when a default has no description, or when a description has no default.

BRAVE reads settings from these sources. A later source wins over an earlier source:

1. The `config.yaml` file in the extension folder.
2. Each file that you pass with `--config`, in the order that you pass them.
3. The file `config.yaml` in `BRAVE_HOME`. The default `BRAVE_HOME` is `~/.brave`.
4. Environment variables that start with `BRAVE`.
5. Command-line overrides.

To change a setting for one run, create a file. Use the nested form:

```yaml
extensions:
  greeter:
    greeting: Hi
```

Pass the file with `--config`. See [core-config.md](./core-config.md) for the full rules.

## 5. The entry point: src/greeter/extension.py

Create `greeter/pyproject.toml` with this content:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "greeter"
version = "1.0.0"
description = "Greeting service and command."
requires-python = ">=3.11"
dependencies = []

[tool.setuptools.packages.find]
where = ["src"]
```

Create `greeter/resources/help/README.md` with this content:

```markdown
# greeter

Greets people. Run `greet --who NAME` to print a greeting.
```

Create `greeter/src/greeter/__init__.py` with this content:

```python
"""The greeter extension package."""
```

Create `greeter/src/greeter/greeter_service.py` with this content:

```python
"""Public capability service that builds greeting messages."""

from __future__ import annotations


class GreeterService:
    """Build greeting messages with a configured greeting word."""

    def __init__(self, greeting: str) -> None:
        self._greeting = greeting

    def greet(self, who: str) -> dict[str, str]:
        """Return a message dictionary for a workflow step."""
        return {"message": f"{self._greeting}, {who}!"}
```

Create `greeter/src/greeter/extension.py` with this content:

```python
"""Entry point for the greeter extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult, ExtensionContract

from greeter.greeter_service import GreeterService


class GreeterExtension(ExtensionContract):
    """Provide a greeting capability and a ``greet`` command."""

    def __init__(self) -> None:
        super().__init__(name="greeter", version="1.0.0", capabilities=("greeter.service",))
        self._service = GreeterService("Hello")

    def on_initialize(self, config=None) -> None:
        """Read the ``greeting`` setting from this extension's section."""
        greeting = str(dict(config or {}).get("greeting", "Hello"))
        self._service = GreeterService(greeting)

    def provide_services(self, context) -> dict[str, object]:
        """Publish the greeting service under its capability name."""
        return {"greeter.service": self._service}

    def cli_commands(self) -> tuple[CliCommand, ...]:
        """Expose the ``greet`` command."""
        return (
            CliCommand(
                name="greet",
                summary="Print a greeting.",
                handler=self._greet,
                parameters=(
                    CliParameter(name="who", description="Who to greet.", default="world"),
                ),
            ),
        )

    def _greet(self, inputs: dict[str, str]) -> CliResult:
        message = self._service.greet(inputs["who"])["message"]
        return CliResult(text=message, data={"message": message})
```

The class is the entry point. The manifest value `greeter.extension:GreeterExtension` names this class.

The hooks run in this order:

1. `__init__` runs when BRAVE creates the object.
2. `on_initialize(config)` runs with the settings of this extension.
3. `on_activate()` runs next. The default does nothing.
4. `provide_services(context)` returns the services that other code can use.
5. `run(context)` runs for active extensions in the `brave` host. It returns a list of `Output` objects.
6. `on_stop()` runs in reverse order when the host stops.

The `greet` command runs when you call `brave exec ... greet`. Commands do not need the `run` hook.

## 6. The minimal CLI command

The `greet` command is defined in section 5. It uses these parts:

- `CliCommand` sets the name, summary, handler, and parameters.
- `CliParameter` sets one input. The input `who` has the default `world`.
- The handler returns `CliResult`. `text` is printed. `data` is kept for machine use. `exit_code` defaults to `0`.

Run the command from the repository root:

```bash
brave exec --extension ./greeter greet --who Ada
```

The output is:

```text
Hello, Ada!
```

Run it without `--who` to use the default:

```bash
brave exec --extension ./greeter greet
```

The output is:

```text
Hello, world!
```

Add `--json` to print JSON. Add `--list` to list all commands.

## 7. Settings example: change the greeting

Create `override.yaml` with this content:

```yaml
extensions:
  greeter:
    greeting: Hi
```

Run:

```bash
brave exec --extension ./greeter --config override.yaml greet --who Ada
```

The output is:

```text
Hi, Ada!
```

Your `on_initialize` method reads the new value. The `greet` command uses the service that `on_initialize` created.

## 8. Capability example: use the service from another extension

The `greeter.service` name is a capability. Any other extension can get the object with this name.

Other extensions do not import your classes. They get the service from the service registry. Your extension publishes the service in `provide_services`.

Declare the capability in `extension.yaml` with `capabilities`. The example already does this.

A workflow can call a peer service with `brave://capability/<service>:<method>`. The method must be public and return a mapping or a dataclass. The workflow example in section 9 calls the `greet` command instead. See [core-workflow.md](./core-workflow.md).

## 9. Workflow example: run greet from a workflow

A workflow is a Serverless Workflow 0.8 YAML file. The `workflows` extension runs these files.

Create a folder named `workflows` next to `greeter`. Create `workflows/greet-cmd.yaml` with this content:

```yaml
id: greet-cmd
name: Greet a person through a command
version: "1.0.0"
specVersion: "0.8"
description: Runs the greet command with one input.
metadata:
  brave.inputs: '{"who":"world"}'
  brave.inputSchema: '{"type":"object","properties":{"who":{"type":"string","description":"Name to greet"}},"required":[]}'
start: Greet
states:
  - name: Greet
    type: operation
    actions:
      - functionRef:
          refName: greet
          arguments:
            command: greet
            arguments:
              who: "${ .inputs.who }"
        actionDataFilter:
          results: "${ .steps.greeting }"
    end: true
functions:
  - name: greet
    operation: brave://command
```

Create `greet-override.yaml` with this content. Replace `/absolute/path/to/workflows` with the full path to the `workflows` folder:

```yaml
extensions:
  workflows:
    workflows_dir: /absolute/path/to/workflows
```

Run the workflow. Replace `/path/to/brave` with the repository path that contains `extensions/workflows`:

```bash
brave exec --extension ./greeter --extension /path/to/brave/extensions/workflows --config greet-override.yaml workflow:run greet-cmd --inputs '{"who":"Ada"}'
```

The run prints `succeeded`. The run folder holds the result. The result of the `greeting` step is `{"text": "Hello, Ada!", ...}`.

Notes for this example:

- `brave.inputs` holds the default input values. A `default` key in `brave.inputSchema` also fills a missing input. A run that has no value for that input fails with `unresolved expression`.
- The workflow run folder is `.brave/workflow-runs` in the current folder. The `workflows` extension writes there.
- The `brave://command` operation runs a command by name. The command must be declared by a started extension.

## 10. Run the tests

The starter folder has a test file. Your extension must pass its tests before you publish it. Run this command from the folder that contains `greeter`:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension test greeter
```

The command exits with `0` when all tests pass.

## 11. Validate the extension

Run this command before you package the extension:

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension validate greeter
```

The command checks the manifest, the SDK range, the entry point, the settings schema, and the folder layout. It prints `valid:` when the extension passes. It prints `error:` lines with a `fix:` line when it finds a problem. See [extension-cli.md](./extension-cli.md).

## 12. Package the extension

```bash
uv run --system-certs python -c "import sys; from brave_core_sdk.extension_cli.extension_command_router import main; sys.exit(main(sys.argv[1:]))" extension package greeter
```

The command validates the extension first. When validation passes, it writes `greeter/dist/greeter-1.0.0.zip`.

## 13. Next steps

- Read [extension-authoring-rules.md](./extension-authoring-rules.md). It lists the rules that every extension must follow.
- Read [core-extensions.md](./core-extensions.md). It explains the manifest and the folder rules in detail.
- Read [brave-core-sdk-reference.md](./brave-core-sdk-reference.md). It lists every public class.
- Read [core-bus.md](./core-bus.md) and [core-interaction.md](./core-interaction.md) when your extension sends messages or asks users questions.

## Not verified on a live host

- Discovery of extensions without `--extension`. The examples pass `--extension` for each folder.
- The `brave` host run with extensions that have a `run` hook and a TTY. These paths need an interactive terminal.
