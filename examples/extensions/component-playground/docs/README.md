# Component Playground Docs

The component-playground example is an SDK-first showcase. It renders each BSML component use case in its own render and code pane, so developers can see the component and its source together.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- Pages: [overview](../resources/help/overview.md), [components](../resources/help/components.md), [snippets](../resources/help/snippets.md), [cli](../resources/help/cli.md)
- Examples guide: [examples/README.md](../../../README.md)

## Settings (`extensions.component-playground.*`)

- `greeting`: greeting template for CLI output. Must include `{name}`.
- `name`: persona shown in CLI and TUI walkthrough messages.
- `times`: number of greeting messages in CLI mode.
- `snippet`: snippet key shown by `/component-playground:snippet` with no argument.

## Capabilities

- Provides: `component.playground.showcase`, `component.playground.preview`.
- Publishes output types: `component.playground.message`, `component.playground.report`.
- Sample values live in `src/component_playground/component_samples.py`.
