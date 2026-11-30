# DOX: examples

## Purpose
Sample extensions and demo code. Use them as teaching material and as the template for new extensions.

## Local Contracts
- Import only these packages in examples: the Python standard library, `brave_core_sdk`, `brave_tui_sdk`, `brave_examples`, and third-party packages that the example declares in its `pyproject.toml`.
- Do not import `brave` or other `src/brave*` internals. Use the public SDK.
- Put helpers shared by examples in `examples/shared/src/brave_examples/`. Reach them through the manifest `import_paths`.
- Keep every example runnable in the CLI and in the TUI.
- Keep demo and domain code here. Do not move it to `src/`.

## Work Guidance
- Use `component-playground` as the canonical template.
- Give each example a `resources/help/README.md`.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py`
- `./bin/build.sh --target extensions`

## Child DOX Index
- [extensions](./extensions/AGENTS.md): example extension rules and per-example folders.
