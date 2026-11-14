# Core configuration

This page explains how BRAVE reads settings. It explains the layers, the key names, and the rules that an extension must follow.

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

The BRAVE home folder is the value of `BRAVE_HOME`. When `BRAVE_HOME` is not set, the folder is `~/.brave`.

## Key names

- Keys use dots to separate levels. Example: `core.log.level`.
- A key in a config file uses nested mappings. The host joins the names with dots.
- An environment variable uses the form `BRAVE_<LEVEL>__<LEVEL>__<NAME>`.
- Each `__` in the variable name starts a new level.
- Each `_` inside one level becomes a dot.

The rules give these results. Each line shows a variable and the key it sets:

```text
BRAVE_CORE_LOG_LEVEL=debug                  -> core.log.level = debug
BRAVE_EXTENSIONS__GREETER__GREETING=Hi      -> extensions.greeter.greeting = Hi
```

Use lower case in config files. Use upper case in environment variables.

## Config files for overrides

An override file sets values for named extensions. Use this form:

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

The engine calls `on_initialize` with the settings of the extension. The settings are the section `extensions.<name>`.

Read a value with a default in your code:

```python
def on_initialize(self, config=None) -> None:
    self._greeting = (config or {}).get("greeting", "Hello")
```

The `config` object has these methods:

| Method | Purpose |
| --- | --- |
| `get(key, default=None)` | Return the value of one key, or `default` when the key is not set. |
| `has(key)` | Return `True` when the key is set. |
| `keys()` | Return all keys as a tuple. |
| `section(prefix)` | Return the keys under one prefix as a dictionary. |
| `source_of(key)` | Return the name of the layer that set the key, or `None`. |
| `as_dict()` | Return all values as a dictionary. |

The `run` hook gets an `EngineContext`. Its `config` field is the complete config object. Use `section("extensions.<name>")` for your own keys.

## Validation

The package `brave.core.config` contains a schema validator named `validate_config`. The runtime does not call it for extension settings. Do not rely on it to check settings. Check your own values in `on_initialize` and raise an error when a value is wrong.

## Not verified on a live host

- The order of the layers was read in code. The layer order was not checked with a live home config file.
- The variable form for the home config file was not run on a live host.
