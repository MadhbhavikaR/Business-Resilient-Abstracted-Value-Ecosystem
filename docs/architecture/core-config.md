# Core configuration

Scope: how BRAVE reads settings, the five config layers, the key names, and how an extension reads its own settings.

## Summary

- A setting has a dotted key, for example `extensions.greeter.greeting`.
- A value comes from one of five layers. A higher layer wins.
- Each extension reads its own settings under `extensions.<name>`.
- The host records the source of each value. Use `source_of` to read it.

## The five layers

Lowest priority first:

| Order | Layer | Where it comes from |
| --- | --- | --- |
| 1 | Extension defaults | The `config.yaml` file in each extension folder. |
| 2 | Config files from the command line | Each `--config FILE` option of `brave exec`. |
| 3 | Home config | The file `config.yaml` in the BRAVE home folder. |
| 4 | Environment variables | Variables that start with `BRAVE_`. |
| 5 | Command line overrides | Overrides given at run time by the host. |

The BRAVE home folder is the value of `BRAVE_HOME`. When `BRAVE_HOME` is not set, the folder is `~/.brave`. The home config file is `config.yaml` in that folder.

## Key names

- Keys use dots to separate levels. Example: `core.log.level`.
- A key in a config file uses nested mappings. The host joins the names with dots.
- An environment variable uses the form `BRAVE_<LEVEL>__<LEVEL>__<NAME>`.
- Each `__` in the variable name starts a new level.
- Each `_` inside one level becomes a dot.

Each line shows a variable and the key it sets:

```text
BRAVE_CORE_LOG_LEVEL=debug                  -> core.log.level = debug
BRAVE_EXTENSIONS__GREETER__GREETING=Hi      -> extensions.greeter.greeting = Hi
```

## Config files for overrides

Pass an override file with `--config FILE` to `brave exec`. The file sets values for named extensions. Use this form:

```yaml
extensions:
  greeter:
    greeting: Hi
```

Pass the file with the `--config` option:

```bash
brave exec --extension ./greeter --config my-override.yaml greet --who Ada
```

## How an extension reads its settings

The engine calls `on_initialize` with the `extensions.<name>` section of the resolved config.

Read a value with a default:

```python
def on_initialize(self, config=None) -> None:
    self._greeting = config.get("greeting", "Hello")
```

The config object has these members:

| Member | Purpose |
| --- | --- |
| `get(key, default=None)` | Return the value of one key, or `default` when the key is not set. |
| `has(key)` | Return `True` when the key is set. |
| `keys` | Property. Return all keys as a tuple. |
| `section(prefix)` | Return the keys under one prefix as a dictionary. |
| `source_of(key)` | Return the name of the layer that set the key, or `None`. |
| `as_dict()` | Return all values as a dictionary. |

The `run` method gets an `EngineContext`. Its `config` field holds the full platform config. Use `section("extensions.<name>")` to read your own keys.

## How BRAVE builds the layers

The engine adds layers in the order shown above. It reads one extension defaults file for each extension. It checks `config.yaml`, `config.yml`, then `config.json` beside the extension manifest and uses the first file that exists. It places those values under `extensions.<name>`.

The engine then applies each `--config FILE` layer in the order supplied. It applies the BRAVE home `config.yaml` when that file exists. It reads environment variables that start with `BRAVE_`. Finally, it applies command-line overrides supplied by the host. A later value replaces an earlier value for the same dotted key.

The resolver keeps the name of the layer that last set each key. Use `source_of(key)` to inspect that name.

## Validation

The package `brave.core.config` defines `validate_config`. The runtime does not call it. Check your values in `on_initialize` and raise an error that names the key and the fix.
