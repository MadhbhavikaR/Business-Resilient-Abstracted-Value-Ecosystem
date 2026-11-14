# DOX: examples/extensions/component-playground

## Purpose
Shows the CLI, TUI, and settings patterns of a BRAVE extension.

## Local Contracts
- Keep the screen in `src/component_playground/playground_screen/`: `playground.tcss` and `playground_controller.py`.
- Keep the BSML fragments for each section in `src/component_playground/playground_screen/components/`.
- Keep the CLI wrapper in `src/component_playground/component_playground_cli.py`.
- Keep the entry point in `src/component_playground/component_playground.py`.
- Keep all Python code in the one package `src/component_playground/`. Keep imports package-qualified, for example `from component_playground.services.snippet_catalog import SnippetCatalog`.

## Verification
- `uv run --system-certs pytest -q tests/extensions/test_hello_world_example.py -k component_playground`
