# brave_tui Extension Docs

The brave_tui extension is the Textual terminal UI. It hosts the command center, workspace panels, bottom panel, and extension settings screens.

- Help manual: [resources/help/README.md](../resources/help/README.md)
- TUI architecture: [docs/architecture/tui.md](../../../docs/architecture/tui.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Interaction

- Type `/` in the command center to open command suggestions.
- Use `Up` and `Down` to move through suggestions, `Tab` to insert, and `Enter` to run.
- Commands are named `<extension>:<command>`. The help manual lists each command page under `resources/help/`.

## Published service

- `tui.sdk`: namespaced extension SDK (commands, capabilities, events, surfaces, status, notifications, artifacts, state, breadcrumbs, workflow, runtime). Author reference: [docs/architecture/tui-sdk-reference.md](../../../docs/architecture/tui-sdk-reference.md).

## Responsibilities

- Renders the workspace, the command center, and the bottom panel.
- Hosts the live terminal view used by `!!` commands listed in `interactive_commands`.
- Applies extension setting descriptions from each extension's `config.yaml` (`settings_schema`).
- Honors the `secrets.locked` blocking event. While it is open, the workspace shows the reason in the footer and does not apply settings changes. A successful master-key login in `/login` closes the event.

Extension-specific behavior stays in each extension. The TUI reads only the public SDK surface in `src/brave_tui_sdk`.
