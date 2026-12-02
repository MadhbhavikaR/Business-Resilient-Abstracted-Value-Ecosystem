"""File templates used by ``brave-core-sdk extension init``."""

from __future__ import annotations

from string import Template

MANIFEST_TEMPLATE: Template = Template(
    """name: $name
version: $version
entry_point: $package.${package}_ext:$class_name
sdk: "$sdk_range"
description: "$description"
"""
)

PACKAGE_INIT_TEMPLATE: Template = Template('"""$description"""\n')

CONFIG_TEMPLATE: Template = Template(
    """# Default values for the $name extension.
settings_schema:
  descriptions:
    exact: {}
    regex: {}
"""
)

PYPROJECT_TEMPLATE: Template = Template(
    """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "$name"
version = "$version"
description = "$description"
requires-python = ">=3.13"
dependencies = []

[tool.setuptools.packages.find]
where = ["src"]
"""
)

EXTENSION_TEMPLATE: Template = Template(
    '''"""Entry point for the $name extension."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brave_core_sdk import CliCommand, ExtensionContract

from $package.${package}_cli_commands import HELLO_COMMAND


class $class_name(ExtensionContract):
    """Minimal extension that reports its own name."""

    def __init__(self) -> None:
        """Register the extension under its manifest name."""
        super().__init__(name="$name", version="$version")

    def cli_commands(self, config: Mapping[str, Any]) -> tuple[CliCommand, ...]:
        """Expose the headless ``hello`` command."""
        return (HELLO_COMMAND,)
'''
)

CLI_TEMPLATE: Template = Template(
    '''"""Headless ``hello`` command for the $name extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliParameter, CliResult


def _hello(inputs: dict[str, str]) -> CliResult:
    greeting = f"Hello, {inputs['who']}!"
    return CliResult(text=greeting, data={"greeting": greeting})


HELLO_COMMAND: CliCommand = CliCommand(
    name="hello",
    summary="Print a greeting from the $name extension.",
    handler=_hello,
    parameters=(
        CliParameter(name="who", description="Who to greet.", default="world"),
    ),
)
'''
)

SCREEN_PACKAGE_INIT_TEMPLATE: Template = Template('"""$screen_package package."""\n')

SCREEN_CLI_TEMPLATE: Template = Template(
    '''"""CLI wiring for the $screen_package package."""
'''
)

SCREEN_CONTROLLER_TEMPLATE: Template = Template(
    '''"""Controller for the $screen_package package."""
'''
)

SCREEN_MODEL_TEMPLATE: Template = Template(
    '''"""Model for the $screen_package package."""
'''
)

SCREEN_BSML_TEMPLATE: Template = Template(
    """<screen id="$screen_package">
  <status id="${screen_package}-status" text="Ready" />
</screen>
"""
)

SCREEN_TCSS_TEMPLATE: Template = Template(
    """#$screen_package {
  layout: vertical;
}
"""
)

SERVICES_PACKAGE_INIT_TEMPLATE: Template = Template('"""$services_package package."""\n')

SERVICES_DEFAULT_TEMPLATE: Template = Template(
    '''"""Default service for the $name extension."""
'''
)

TEST_TEMPLATE: Template = Template(
    '''"""Smoke tests for the $name extension."""

from $package.${package}_ext import $class_name
from $package.${package}_cli_commands import HELLO_COMMAND


def test_extension_name_matches_manifest() -> None:
    """The contract name must match the manifest name."""
    assert $class_name().name == "$name"


def test_hello_command_returns_greeting() -> None:
    """The headless command must return the greeting through invoke()."""
    result = HELLO_COMMAND.invoke({"who": "Ada"})

    assert result.text == "Hello, Ada!"
    assert result.exit_code == 0
'''
)

HELP_README_TEMPLATE: Template = Template(
    """# $name

$description

## Manuals

- [Overview](../../README.md): what this extension does and how to develop it.

## Usage

Run the headless command from a terminal:

```shell
brave exec --extension . hello --who Ada
```

Describe how a user runs this extension in the TUI.
"""
)

PROJECT_README_TEMPLATE: Template = Template(
    """# $name

$description

## Commands

```shell
brave-core-sdk extension validate   # check manifest, SDK range, entry point, layout, config
brave-core-sdk extension test       # run tests in tests/
brave extension run                 # run the extension locally (needs the BRAVE platform)
brave-core-sdk extension package    # build dist/$name-$version.zip
```

## Headless CLI

Run extension commands without the TUI:

```shell
brave exec --extension . --list           # list commands
brave exec --extension . hello --who Ada  # run the hello command
brave exec --extension . --json hello     # print the result as JSON
brave exec --extension . hello --help     # show the command's inputs
```

The command is declared in `src/$package/${package}_cli_commands.py`. Add more commands
there and return them from `cli_commands(config)` in `src/$package/${package}_ext.py`.

## Layout

- `extension.yaml`: manifest (only `name`, `version`, and `entry_point` are required)
- `config.yaml`: required. Holds default values and their `settings_schema` descriptions
- `src/$package/`: extension code
- `src/$package/${package}_cli_commands.py`: headless CLI commands
- `src/${package}_main_screen/`: screen package
  (`*_cli.py`, `*_controller.py`, `*_model.py`, `.bsml`, `.tcss`)
- `src/${package}_services/`: shared service modules
- `tests/`: pytest tests
- `resources/help/README.md`: help index shown to users
"""
)

GITIGNORE_TEMPLATE: Template = Template(
    """__pycache__/
.pytest_cache/
dist/
*.pyc
"""
)
