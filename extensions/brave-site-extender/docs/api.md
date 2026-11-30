# brave-site-extender API

## Command

| Command | Surface | Purpose |
|---------|---------|---------|
| `site:generate` | CLI | Write a new extension from an `analysis.yaml` file. |

### `site:generate` arguments

| Argument | Required | Meaning |
|----------|----------|---------|
| `analysis` | yes | Path to the `analysis.yaml` file that `webui:analyze` writes. |
| `base_url` | yes | Base URL of the captured API. It must start with `http://` or `https://`. A trailing `/` is removed. |
| `name` | yes | Name of the new extension. Use lowercase letters, digits, and hyphens. Start with a letter. |

The command writes the project to `<output_directory>/<name>`.

## Errors

| Condition | Message starts with | Fix |
|-----------|---------------------|-----|
| `output_directory` is empty | `output_directory is not set` | Set `output_directory` in `extensions.brave-site-extender`. |
| `analysis` file does not exist | `analysis file '...' not found` | Run `webui:analyze` first. |
| `analysis` file is not valid YAML | `analysis file '...' is not valid YAML` | Run `webui:analyze` again. |
| `analysis` file lacks a key | `analysis file '...' lacks ...` | Run `webui:analyze` again. |
| `base_url` has no `http://` or `https://` | `base_url '...' is not a URL` | Pass the API host, for example `https://api.example.com`. |
| `name` is not valid | `name '...' is not valid` | Use lowercase letters, digits, and hyphens. Start with a letter. |
| Target folder is not empty | `target '...' is not empty` | Use a new name, or remove the files in that folder. |

The `analysis` file must have these keys: `start_path`, `pages`, `transitions`, `matched_calls`, and `unmatched_calls`.

## Settings

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `extensions.brave-site-extender.output_directory` | str | `~/.brave/brave-site-extender/generated` | Parent folder for generated extensions. The `~` is expanded. |

## Capabilities

This extension exports no capabilities and no services.

## Generated project

The command writes these paths under `<output_directory>/<name>`:

| Path | Content |
|------|---------|
| `extension.yaml`, `config.yaml`, `pyproject.toml` | Manifest, settings, and packaging. |
| `README.md`, `resources/help/README.md` | Generated readme. |
| `docs/api.md` | Table of generated operations. |
| `workflows/<name>_replay_flow.yaml` | Replay workflow for the captured flow. |
| `src/<package>/` | Extension entry point, operation files, and command files. `<package>` is `<name>` with hyphens replaced by underscores. |
| `tests/test_<package>_runtime.py` | Runtime test. |

Each captured method and path pair becomes one operation. Its name comes from the captured path.
