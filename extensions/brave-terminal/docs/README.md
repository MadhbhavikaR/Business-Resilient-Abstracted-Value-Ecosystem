# brave-terminal

The `brave-terminal` extension runs shell commands from the BRAVE command center.

## Start here

- [API reference](./api.md): command-center input and services.
- [Configuration](./configuration.md): shell selection, command time limits, output display, and shell state.
- [Terminal help](../resources/help/terminal.md): command prefixes, key controls, and output behavior.
- [User help index](../resources/help/README.md): available help pages.

## Command prefixes

| Input | Behavior |
|---|---|
| `!<command>` | Runs a command and replaces the input with its output. |
| `!!<command>` | Runs a command and shows its output in the bottom panel. |
| `<text> !<command>` | Runs the command and replaces only the command portion of the input. |

The extension publishes captured command output on the `terminal.output` message channel.

## Requirements

The extension uses the `tui.sdk` service from [brave_tui](../../brave_tui/docs/README.md). It does not register command-center behavior when that service is unavailable.

## Related platform documentation

- [TUI architecture](../../../docs/architecture/tui.md)
- [Sessions](../../../docs/architecture/sessions.md)
- [Message bus](../../../docs/architecture/core-bus.md)
