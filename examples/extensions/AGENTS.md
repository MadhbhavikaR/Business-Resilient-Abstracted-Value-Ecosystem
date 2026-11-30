# DOX: examples/extensions

## Purpose
Example extension folders. Each folder is one runnable example.

## Local Contracts
- Give each example its own `extension.yaml`, `config.yaml`, `pyproject.toml`, and `resources/help/README.md`.
- Map each `entry_point` to an importable module under `src/`.
- Keep screen files for one example under that example's `src/<screen_name>/` folder.
- Keep workflow definitions under `workflows/`. Keep command behavior in step with them.
- Keep the manifest free of unknown fields.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py`
- `brave-core-sdk extension validate examples/extensions/<name>`

## Child DOX Index
- [component-playground](./component-playground/AGENTS.md): CLI, TUI, and settings sample.
- [inter-extension-communication-demo](./inter-extension-communication-demo/AGENTS.md): cross-extension capability sample.
- [workflow-dsl-demo](./workflow-dsl-demo/AGENTS.md): workflow sample.
