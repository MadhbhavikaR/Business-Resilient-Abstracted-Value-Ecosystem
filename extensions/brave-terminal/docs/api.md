# brave-terminal API

This page describes the terminal input, services, and message channel provided by brave-terminal.

## Command-center input

| Input | Behavior |
|---|---|
| `!<command>` | Runs a shell command and replaces the command-center input with its output. |
| `!!<command>` | Runs a shell command and displays the output in the bottom panel. |
| `<text> !<command>` | Runs the command and replaces only the command portion of the input. |

The `!!` input supports programs listed in `interactive_commands` or added through `/terminal:allow`. Use `/terminal:disallow` to remove a program from the saved allowlist.

## Services and messages

| Name | Type | Purpose |
|---|---|---|
| `terminal.shell` | Service | Exposes the terminal extension's shell integration. |
| `terminal.output` | Message channel | Carries captured command output. |

The extension requires the `tui.sdk` service from brave_tui. It does not register command-center input when that service is unavailable.

## Settings

See [Configuration](./configuration.md) for time limits, output retention, shell selection, and persistent shell state.

## Related pages

- [Overview](./README.md)
- [Terminal help](../resources/help/terminal.md)
- [TUI architecture](../../../docs/architecture/tui.md)
