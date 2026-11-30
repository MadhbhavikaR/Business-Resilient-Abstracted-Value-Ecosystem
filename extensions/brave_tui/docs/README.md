# brave_tui Extension Docs

The brave_tui extension is the Textual terminal UI. It hosts the command center, workspace panels, bottom panel, and extension settings screens.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- TUI architecture: [docs/architecture/tui.md](../../../docs/architecture/tui.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Interaction

- Type `/` in the command center to open command suggestions.
- Use `Up` and `Down` to move through suggestions, `Tab` to insert, and `Enter` to run.
- Commands use the `<namespace>:<command>` form, such as `/session:list`. The help manual lists each command page under `resources/help/`.

## Canvas commands

- `canvas:render`: render a Mermaid flowchart as text. Help: [canvas-render.md](../resources/help/canvas-render.md).
- `canvas:validate`: check a Mermaid flowchart. Help: [canvas-validate.md](../resources/help/canvas-validate.md).
- `canvas:tui`: open an interactive viewer for a Mermaid flowchart. Help: [canvas-tui.md](../resources/help/canvas-tui.md).
- Reference for inputs, settings, and exit codes: [api.md](./api.md).

## Published service

- `tui.sdk`: namespaced extension SDK (commands, capabilities, events, surfaces, status, notifications, artifacts, state, breadcrumbs, workflow, runtime). Author reference: [docs/architecture/tui-sdk-reference.md](../../../docs/architecture/tui-sdk-reference.md).

## Responsibilities

- Renders the workspace, the command center, and the bottom panel.
- Applies extension setting descriptions from each extension's `config.yaml` (`settings_schema`).

Extension-specific behavior stays in each extension. The TUI reads only the public SDK surface in `src/brave_tui_sdk`.
