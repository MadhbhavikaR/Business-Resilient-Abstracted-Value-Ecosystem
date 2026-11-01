# component-playground CLI mode

When no TUI services are available, this extension emits:

- `component.playground.message` (repeated `times` times)
- `component.playground.report` (single summary payload)

Key configuration:

- `greeting` must include `{name}`
- `name` identifies the developer persona used in outputs
- `times` controls how many greeting outputs are emitted
- `snippet` is the default snippet key shown in TUI commands
