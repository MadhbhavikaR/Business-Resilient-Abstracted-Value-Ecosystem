# tui:screen, tui:keys, tui:command

## Synopsis

`brave exec tui:screen`
`brave exec tui:keys --keys "<key> [key ...]"`
`brave exec tui:command --command <name> [--args "<arg> ..."]`

## Description

Control the BRAVE TUI that is running in another terminal. The TUI opens a local control socket when it starts. These commands send one request to that socket.

- `tui:screen` prints the text of the current screen. Use it to read the state before you act.
- `tui:keys` presses keys in order. Use Textual key names, such as `ctrl+r`, `escape`, or `enter`. Separate keys with spaces.
- `tui:command` runs a command in the command center, as if you typed it. Quote any argument that has a space.

The socket is local. Only the same user can reach it. The socket file exists only while a TUI runs.

## Inputs

| Command | Flag | Type | Required |
|---|---|---|---|
| `tui:keys` | `--keys` | text, keys separated by spaces | yes |
| `tui:command` | `--command` | text | yes |
| `tui:command` | `--args` | text, separated by spaces | no |

## Valid Combinations

| Source | Result | Exit code |
|---|---|---|
| A TUI is running | Screen text, or `pressed <keys>`, or `ran <command>` | 0 |
| No TUI is running | `no BRAVE TUI is running ... fix: start BRAVE with brave and retry` | 1 |
| The TUI rejects the request, for example an empty key list | The TUI error text | 1 |

## Examples

1. Read the screen.
   `brave exec tui:screen`
   Result: the screen text.

2. Open the sessions sidebar.
   `brave exec tui:keys --keys "ctrl+r"`
   Result: `pressed ctrl+r`.

3. Run a command.
   `brave exec tui:command --command session:list`
   Result: `ran session:list`.

## Limits

- The commands reach only what the command center and the keys can reach. A screen with no command or key path cannot be driven.
- A command that needs a form or a confirmation needs more `tui:keys` steps. Read `tui:screen` between steps.
- Only one BRAVE TUI owns the socket. A second TUI logs an error and does not serve requests.

## See Also

- [Status Command](status.md)
- [Help Command](help.md)
