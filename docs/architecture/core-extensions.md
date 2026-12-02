# Core extensions: manifest, layout, and entry point

Scope: the manifest file, the folder layout, and the entry point of an extension.

An extension is a folder. The folder has a manifest file named `extension.yaml`. The manifest sets the name, version, Python entry point, and capabilities of the extension.

## Folder layout

```text
my-extension/
  extension.yaml            required: the manifest
  config.yaml               settings: default values and the settings schema
  pyproject.toml            Python package metadata and third-party imports
  resources/help/README.md  required: help text
  src/<package>/            Python code
  workflows/                optional: workflow files (.yaml or .yml)
```

Every extension folder with `extension.yaml` must contain `resources/help/README.md`.

Use one Python package under `src/`. The package name must start with the extension name. Replace hyphens with underscores in the package name. For example, the extension `my-ext` uses the package `my_ext`.

Do not place an `*.egg-info` folder at the top level of `src/`. Validation fails when that folder exists.

## Manifest fields

The manifest is a YAML mapping. BRAVE rejects unknown field names. The table lists every allowed field.

| Field | Type | Required | Default | Rules |
| --- | --- | --- | --- | --- |
| `name` | string | yes | none | A non-empty string. The entry point class must pass the same value to `super().__init__`. The `validate` command checks this. |
| `version` | string | no | `"0.1.0"` | A non-empty string. |
| `description` | string | no | `""` | Text that describes the extension. |
| `sdk` | string | yes for `validate` | none | A version range for the SDK. Use `">=0.2,<0.3"` with core SDK 0.2.x. The `validate` command checks the range against the SDK version. |
| `tui_sdk` | string | no | `""` | A PEP 440 version range. Use `">=0.1,<0.2"`. Leave empty to skip the check. |
| `entry_point` | string | yes | none | Form `module:Class`. For example `greeter.extension:GreeterExtension`. |
| `dependencies` | list | no | `[]` | Other extensions. See below. |
| `capabilities` | list of strings | no | `[]` | Names of services that this extension provides. |
| `required_capabilities` | list of strings | no | `[]` | Names of services that this extension needs. |
| `input_types` | list of strings | no | `[]` | Message types that this extension accepts. |
| `output_types` | list of strings | no | `[]` | Message types that this extension publishes. |
| `constraints` | mapping | no | `{}` | A mapping with string keys. The loader stores it. |
| `import_paths` | list of strings | no | `[]` | Extra folders for imports. Each path is relative to the extension folder. |
| `workflows` | list of strings | no | `[]` | Workflow files that this extension declares. Each entry has the form `workflows/<file>.yaml` or `workflows/<file>.yml`. The file must sit directly under `workflows/`. The `brave-workflows` extension registers each file as a slash command `/<extension>:<id>` and as a CLI id `<extension>:<id>`. |

### Example manifest

```yaml
name: greeter
version: "1.0.0"
description: Greets people.
sdk: ">=0.2,<0.3"
entry_point: greeter.extension:GreeterExtension
capabilities:
  - greeter.service
```

### Dependencies

Each entry in `dependencies` takes one of two forms.

String form. The version must be an exact pin in the form `<name>==<version>`:

```yaml
dependencies:
  - "brave-http-client==0.1.0"
```

Object form. It takes `name`, `version`, and `source`:

```yaml
dependencies:
  - name: brave-http-client
    version: "0.1.0"
    source: "local:../brave-http-client"
```

The `source` value starts with one of these schemes: `local:`, `git:`, `pypi:`, or `zip:`.

Put Python packages from PyPI in `pyproject.toml`. Do not list them in `dependencies`.

## Entry point

The `entry_point` value names a Python class. The class must be a subclass of `ExtensionContract`. Import it from `brave_core_sdk`.

```python
from brave_core_sdk import ExtensionContract


class GreeterExtension(ExtensionContract):
    def __init__(self) -> None:
        super().__init__(name="greeter", version="1.0.0")
```

The `name` in `super().__init__` must equal the `name` in `extension.yaml`.

The contract methods are described in [brave-core-sdk-reference.md](./brave-core-sdk-reference.md). The engine calls `on_initialize`, `on_activate`, `provide_services`, and `on_stop`. See [engine.md](./engine.md).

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

List every third-party import in `[project].dependencies`. Run `validate` after you change the imports.

## Settings file

`config.yaml` holds default values. It also holds the `settings_schema` block. See [core-config.md](./core-config.md).

## Help file

`resources/help/README.md` holds the help text for the extension. Write the help text in plain words. Describe each command and each setting.
