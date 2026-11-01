# Core Config

Configuration is a set of named layers merged into one flat, dotted-key `Config` with per-key source tracking. Code lives in `src/brave/core/config/` with tests mirrored under `tests/core/config/`.

## Components

| Module | Class / function | Responsibility |
| --- | --- | --- |
| `models.py` | `Config` | Frozen mapping of dotted key -> value plus key -> source layer; `get`, `has`, `keys`, `source_of`, `section(prefix)`, `as_dict()` |
| `file.py` | `load_config_file(path)`, `flatten_mapping(data, prefix)` | Parse YAML/JSON config files into `(layer name = file stem, flat dotted mapping)` |
| `env.py` | `env_layer(prefix="BRAVE", environ=None)` | Environment variables as a string-valued layer |
| `resolver.py` | `resolve_config(layers)` | Merge named layers left-to-right (later wins) into a `Config` |
| `validation.py` | `validate_config(config, schema)` | Required/type/allowed rules per dotted key; all violations collected in one error |

Core errors live in `src/brave/core/exceptions/`: `ConfigError` (base), `ConfigValidationError`.

## Standardized layer model

Layer precedence (low to high) as assembled by `BootstrapCompositionRoot.build_config(...)`:

| # | Layer name | Source | Notes |
| --- | --- | --- | --- |
| 1 | `ext:<plugin>` | the plugin's own optional `config.yaml`/`.yml`/`.json`, shipped in its directory | keys namespaced under `extensions.<name>.`; lowest precedence, never modified at runtime |
| 2 | `file:<stem>` | global central config files passed in order (e.g. `base.yaml` then `local.yaml`) | later file wins; layer name is the file stem, so stems must be unique |
| 3 | `home` | user-home config at `<brave_home>/config.yaml` (`$BRAVE_HOME`, else `~/.brave`) | loaded only when that file exists; pass `home_path=None` to skip — see [Core Secrets](./core-secrets.md) for resolution and permissions |
| 4 | `env` | environment variables | always last, so it wins for ops/runtime overrides |

Rules:

- **Flat dotted keys** everywhere; nested YAML is flattened at load time. Every key records which layer won it (`config.source_of(key)`), making any override auditable.
- **Global platform keys stay at the root**: `db.host`, `log.level`, `general.log.file.enabled`, ...
- **User-home layer** (`home`): resolved from `$BRAVE_HOME`, else `~/.brave`; an absent file contributes nothing to the merge — see [Core Secrets](./core-secrets.md).
- **Plugin-specific keys are always namespaced** under `extensions.<plugin_name>.`; higher layers may override them (central file section or env variable). Plugins read their slice with `config.section("extensions.<name>")`.
- **Environment naming**: `<PREFIX>_<REST>` where `<REST>` splits on double underscores into path segments and single underscores inside a segment become dots — `BRAVE_DB__HOST` -> `db.host`, `BRAVE_LOG_LEVEL` -> `log.level`, `BRAVE_EXTENSIONS__COMPONENT-PLAYGROUND__TIMES` -> `extensions.component-playground.times`. Values stay raw strings; variables are sorted for determinism.
- **Validation is uniform**: `validate_config(config, schema)` rules (`required`, `type`, `allowed`) apply to any dotted key, including namespaced plugin keys; all problems are reported together in one `ConfigValidationError`.

## Usage

```python
from brave.bootstrap import BootstrapCompositionRoot
from brave.core.config import validate_config

registry = BootstrapCompositionRoot.build_extension_registry(["examples/extensions"])
config = BootstrapCompositionRoot.build_config(
    ["base.yaml", "local.yaml"],        # later file wins
    environ=os.environ,                 # env always wins
    extensions=registry,                # plugin defaults are the floor
    # home_path defaults to auto -> the user-home layer (~/.brave/config.yaml); pass None to skip it
)
validate_config(config, {"db.host": {"required": True, "type": str}})
```

## Framework-level keys

- `log.level`: console/root logger level (`debug|info|warning|error|critical`).
- `general.log.file.enabled`: enable framework-wide rotating file logging.
- `general.log.file.path`: target file path (default `~/.brave/logs/brave.log`).
- `general.log.file.level`: file log level (defaults to `log.level`).
- `general.log.file.max_mb`: maximum file size before rotation (default `50`).
- `general.master_login.timeout_minutes`: master-key session timeout in minutes before TUI re-locks (default `15`).
- `general.master_login.warn_before_minutes`: warning lead time in minutes before timeout warning prompts (default `2`).
