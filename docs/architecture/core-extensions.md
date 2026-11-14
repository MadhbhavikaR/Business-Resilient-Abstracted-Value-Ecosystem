# Core extensions: manifest, layout, and entry point

An extension is a folder. The folder has a manifest file named `extension.yaml`. The manifest tells BRAVE the name, the version, the Python entry point, and the capabilities of the extension.

## Folder layout

```text
my-extension/
  extension.yaml          required: the manifest
  config.yaml             required for settings: default values and descriptions
  pyproject.toml          required: Python package metadata and third-party imports
  resources/help/README.md  required: help text
  src/<package>/          Python code. BRAVE adds src/ to the import path.
  tests/                  tests. Run them with the extension CLI.
  workflows/              optional: Serverless workflow files (.yaml)
  dist/                   created by the package command
```

Every extension folder with `extension.yaml` must contain `resources/help/README.md`.

Use one Python package under `src/`. The package name must start with the extension name. Replace hyphens with underscores in the package name. For example, the extension `my-ext` uses the package `my_ext`.

Do not place an `*.egg-info` folder in `src/`. Validation fails when that folder exists at the top level of `src/`.

## Manifest fields

The manifest is a YAML mapping. BRAVE rejects unknown field names. Every field in the table is the complete list of allowed fields.

| Field | Type | Required | Default | Rules |
| --- | --- | --- | --- | --- |
| `name` | string | yes | none | Lowercase. Starts with a letter. Uses only letters, digits, `_`, and `-`. The class `name` passed to `super().__init__` must equal this value. |
| `version` | string | no | `"0.1.0"` | Starts with `N.N.N`. For example `1.0.0`. |
| `description` | string | no | `""` | Text that describes the extension. |
| `sdk` | string | yes for validation | none | A version range. The range must include `0.1.2`. Use `">=0.1,<0.2"`. |
| `entry_point` | string | yes | none | Form `module:Class`. For example `greeter.extension:GreeterExtension`. |
| `dependencies` | list | no | `[]` | Other extensions. See below. |
| `capabilities` | list of strings | no | `[]` | Names of services that this extension provides. |
| `required_capabilities` | list of strings | no | `[]` | Names of services that this extension needs. |
| `input_types` | list of strings | no | `[]` | Message types that this extension accepts. |
| `output_types` | list of strings | no | `[]` | Message types that this extension publishes. |
| `constraints` | mapping | no | `{}` | Free-form mapping. Its effect is not verified on a live host. |
| `import_paths` | list of strings | no | `[]` | Extra folders for imports. Each path is relative to the extension folder. |

### Example manifest

```yaml
name: greeter
version: "1.0.0"
description: Greets people.
sdk: ">=0.1,<0.2"
entry_point: greeter.extension:GreeterExtension
capabilities:
  - greeter.service
```

### Dependencies

Each entry in `dependencies` takes one of two forms.

String form:

```yaml
dependencies:
  - "http-client==0.1.0"
```

Object form:

```yaml
dependencies:
  - name: http-client
    version: "0.1.0"
    source: "local:../http-client"
```

The `source` value starts with one of these schemes: `local:`, `git:`, `pypi:`, or `zip:`. Each dependency must name an extension that BRAVE can find.

Python packages from PyPI go in `pyproject.toml`. Do not list them in `dependencies`.

The string form was not run on a live host. Use the object form when the string form fails.

## Entry point

The `entry_point` value names a Python class. The class must be a subclass of `ExtensionContract`. Its import path is `brave_core_sdk.ExtensionContract`.

```python
from brave_core_sdk import ExtensionContract


class GreeterExtension(ExtensionContract):
    def __init__(self) -> None:
        super().__init__(name="greeter", version="1.0.0")
```

The `name` in `super().__init__` must equal the `name` in `extension.yaml`. The host stops when the two names differ.

The class must have a constructor that takes no arguments. The starter extension uses this form. The host creates the object with no arguments.

The methods that the host calls are described in [brave-core-sdk-reference.md](./brave-core-sdk-reference.md). The host calls them in this order: `on_initialize`, `on_activate`, `provide_services`, `run`, and `on_stop`. See [engine.md](./engine.md).

## Python packaging

`pyproject.toml` describes the package. The minimal file is:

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

List every third-party import in `[project].dependencies`. The validator checks these declarations. Run `validate` after you change the imports. The check of each import was not run on a live host.

## Settings file

`config.yaml` holds default values. It also holds the `settings_schema` block. See [core-config.md](./core-config.md).

## Help file

`resources/help/README.md` holds the help text for the extension. Write it in plain words. Describe each command and each setting.

## Not verified on a live host

- The `constraints` field. The code stores this value. No code path checked in this review reads a key from it.
- The string form of `dependencies` on a live host.
- How BRAVE finds extensions that are not named with `--extension`. The host starts an empty platform when no `--extension` is given.
