# Core Extensions

The extension system lets the platform grow capabilities without modifying core code. An extension is a directory with an `extension.yaml` manifest (plus optional files); discovery finds manifests, the resolver can install/load dependency sources, the loader builds contract instances, the lifecycle drives their hooks, and the registry answers capability/dependency questions. All code lives in `src/brave/core/extensions/` with tests mirrored under `tests/core/extensions/`.

The public extension contracts are published as the `brave-core-sdk` wheel from `src/brave_core_sdk`. External extension repositories should import contracts from `brave_core_sdk`.

## Components

| Module | Class / function | Responsibility |
| --- | --- | --- |
| `contract.py` | `ExtensionContract` | Base class: metadata (name, version, capabilities, input/output types, prerequisites) plus hooks `on_initialize(config)` / `on_activate()` / `on_stop()` / `cli_contract()` |
| `cli_contract.py` | `CliExtensionContract`, `CliInvocation` | Immutable CLI execution metadata consumed by framework validation and tooling |
| `dependency.py` | `ExtensionDependency` | Strict dependency entry parser (`name`, exact `version`, optional `source`) |
| `manifest.py` | `ExtensionManifest` | Parsed, validated declaration; `from_dict`, `from_file`, `to_dict`; `source_path` records where a file-loaded manifest came from |
| `discovery.py` | `discover_extensions(paths)` | File or directory paths (directories scanned recursively for `extension.yaml`/`.yml`/`.json`); results sorted by name |
| `resolution.py` | `build_extension_registry_from_sources(paths)` | Resolves local/git/pypi/zip source refs, installs remote sources, recursively resolves dependency sources, and validates exact dependency versions. For committed manifests, prefer `pypi:`/`git:`; reserve `local:`/`zip:` for local development/testing. |
| `loader.py` | `load_extension(manifest)` | Imports the `module:attribute` entry point and builds a contract instance |
| `lifecycle.py` | `ExtensionLifecycle` | Per-extension state machine with validated transitions and hook dispatch |
| `registry.py` | `ExtensionRegistry` | Manifest store with name, capability, and dependency lookups |

Core errors live in `src/brave/core/exceptions/`: `ExtensionError` (base), `ExtensionNotFoundError`, `InvalidManifestError`, `ExtensionLoadError`.

## Plugin layout (canonical)

```
plugin-name/
  extension.yaml                # required: identity + entry_point
  config.yaml                   # required: default extension settings
  src/                          # required: extension Python modules
    <entry_module>.py           # required by manifest entry_point (<entry_module>:<ExtensionClass>)
    <screen_family>/            # required: one folder per TUI screen family (name by purpose)
      <screen_family>.bsml      # required: screen-family view contract
      <screen_family>.tcss      # required: screen-family style contract
      <screen_family>_controller.py  # required: controller wiring (events/services/flow)
      <screen_family>_model.py       # required: screen-local model types/state
      <screen_family>_cli.py         # required: CLI command contract for this screen family
      components/               # optional: split BSML fragments for composition
    services/
      <service_name>_service.py # shared provider/consumer services
  resources/
    help/
      README.md                 # required manual index page
      service.md                # additional help pages as needed
  docs/                         # required extension-local documentation boundary
  tests/                        # required extension-local test boundary
  workflows/                    # required workflow asset boundary (can start empty)
```

Use this plugin layout as the enforced extension directory shape for first-party extensions. `config.yaml` is plain nested YAML in the same format as central config files; at resolution time its keys are namespaced under `extensions.<name>.` (see [core-config.md](core-config.md)). The manifest is never modified at runtime — persisted overrides belong to central config files or environment variables, which always win.

### Runtime screen contract rule

- Active runtime screen contracts must live under `src/<screen_family>/`.
- No alternate runtime screen asset path is allowed.

## Contracts

- **Manifest fields**: `name` (required), `version` (default `"0.1.0"`), `entry_point`, `dependencies`, `capabilities`, `required_capabilities`, `input_types`, `output_types`, `constraints`. Unknown fields raise `InvalidManifestError`; list fields must be non-empty strings; `version` must be a string (quote numeric-looking values in YAML).
- **Dependency contract**: each dependency must pin an exact version. Supported forms are `"name==1.2.3"` or mapping `{name, version, source?}` where `source` can be `local:<path>`, `git:<repo>`, `pypi:<package>`, or `zip:<archive>`. Committed manifests should prefer `pypi:`/`git:` sources; use `local:`/`zip:` only for local development/testing workflows.
- **Discovery**: each path may be a manifest file or a directory scanned recursively for `extension.yaml`/`extension.yml`/`extension.json`; missing paths raise `FileNotFoundError`, duplicate names across the whole scan raise `InvalidManifestError`, results are sorted by extension name.
- **Resolution**: dependency sources are resolved recursively; remote refs are installed with pip in the current interpreter (falling back to `uv pip` when `pip` is unavailable); discovered dependency manifest versions must match declared exact pins.
- **Loader**: `entry_point` is `"module:attribute"`; the target must be callable (class or zero-argument factory) and produce an `ExtensionContract` whose `name` matches the manifest — any failure raises `ExtensionLoadError`. The manifest's directory is added to `sys.path` so plugins import without installation.
- **CLI contract validation**: engine startup requires every non-`tui` extension to return a Pydantic-validated `CliExtensionContract` whose `extension_name` matches the extension and whose `strategy` is `"cli-first"`; invalid contracts fail startup. The default runtime invocation for non-interactive extensions is `brave extension run <extension-name>`.
- **Lifecycle states**: `loaded -> initialized -> active -> stopped`; transitions are validated before hooks run, and a hook that raises leaves the previous state so it can be retried. Unknown extensions raise `ExtensionNotFoundError`, invalid transitions raise `ValueError`.
- **Registry**: preserves registration order; duplicate names raise `ValueError`; `get`/`has`/`names`, `with_capability(capability)`, `missing_dependencies(name)`; unknown lookups raise `ExtensionNotFoundError`.


## Usage

```python
from brave.bootstrap import BootstrapCompositionRoot

registry = BootstrapCompositionRoot.build_extension_registry(
    ["pypi:brave-foo==1.2.3", "git:https://example.com/brave-bar.git"]
)
config = BootstrapCompositionRoot.build_config(["base.yaml"], extensions=registry)
section = config.section("extensions.component-playground")  # {"greeting": ..., ...}
```
