# DOX: examples/extensions/component-playground

## Purpose
Shows the CLI, TUI, and settings patterns of a BRAVE extension.

## Local Contracts
- Keep the screen in `src/component_playground/playground_screen/`: `playground.tcss` and `playground_controller.py`.
- Keep the BSML fragments for each section in `src/component_playground/playground_screen/components/`.
- Keep the CLI wrapper in `src/component_playground/component_playground_cli.py`.
- Keep the entry point in `src/component_playground/component_playground.py`.
- Keep all Python code in the one package `src/component_playground/`. Keep imports package-qualified, for example `from component_playground.services.snippet_catalog import SnippetCatalog`.
- Keep the sample values in `GENERIC_USECASE_VALUES` and `GENERIC_USECASE_OPTIONS` in `component_samples.py`. The page and the `/demo` form both read them. Do not copy them.
- Draw the `mermaid` page only through `sdk.canvas.render_mermaid`. Outside the TUI, the page shows a placeholder line, so the CLI output needs no renderer.
- Draw the `/component-playground:diagram` screen only through `sdk.canvas.attach_diagram` (in the `ready` event) and `sdk.canvas.open_viewer`. Its BSML is `components/diagram-canvas-demo.bsml`.
- Prefix every selector in `playground.tcss` with `component-playground-`. The runtime rejects the whole stylesheet otherwise. Select the variant with `:last-child`, not with a sample id.

## Verification
- `uv run --system-certs pytest -q examples/extensions/component-playground/tests/test_hello_world_example.py -k component_playground`
