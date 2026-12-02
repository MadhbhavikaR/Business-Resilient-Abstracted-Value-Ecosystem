# Configure brave-terminal

This page describes the shell and output settings for the terminal extension.

Set these keys under `extensions.brave-terminal`:

| Setting | Default | Purpose |
|---|---:|---|
| `ttl_seconds` | `10` | How long a `!` command result stays on the message bus. |
| `block_timeout_seconds` | `60` | Maximum run time for a `!!` command. It does not apply to live terminal programs. |
| `interactive_commands` | `["pi"]` | Programs that run in the live terminal view. |
| `output_preview_lines` | `10` | Number of output lines shown while a result is collapsed. |
| `output_file_ttl_seconds` | `600` | How long a saved full-output file remains available. |
| `show_bang_in_terminal` | `true` | Also show `!` command output in the bottom panel. |
| `shell` | empty | Shell command used to run `!` and `!!` commands. |
| `persist_shell_state` | `true` | Keep the working directory and exported variables between `!` commands on POSIX systems. |
| `colour_output` | `true` | Request and display ANSI colour output. |

## Shell state

When `persist_shell_state` is enabled on POSIX systems, a `cd` or `export` in one `!` command affects the next `!` command.

The `!!` command and the `terminal:run` CLI command start a new process. PowerShell does not preserve shell state.

## Related pages

- [Extension overview](./README.md)
- [Terminal help](../resources/help/terminal.md)
- [TUI architecture](../../../docs/architecture/tui.md)
