# Terminal

The terminal extension runs shell commands from the command center.

## Commands

| Input | Behaviour |
|---|---|
| `!<command>` | Runs the command. Replaces the command-center text with the output on one line. Publishes the output to the `terminal.output` bus channel. Shows the output in the terminal window when `show_bang_in_terminal` is true. |
| `<text> !<command>` | Runs the command when `!` follows a space anywhere in the line. Replaces only `!<command>` with the output, for example `/command !date` becomes `/command <date output>`. The line is not run. `!!` is not supported mid-line. |
| `!!<command>` | Runs the command. Shows the output in the terminal window under the workspace. The command center is hidden until the command exits or `block_timeout_seconds` expires. On timeout the process is killed. A command named in `interactive_commands` (for example `pi`) runs as a live terminal instead. Press `ctrl+q` to leave it. |

## Settings

- `ttl_seconds`: seconds a `!` entry stays on the bus channel.
- `block_timeout_seconds`: maximum run time for `!` and `!!` commands.
- `show_bang_in_terminal`: show `!` output in the terminal window too.
- `shell`: shell that runs commands, with optional arguments (default: empty, which uses the platform default).
- `output_preview_lines`: output lines shown while an entry is collapsed (default: 10).
- `output_file_ttl_seconds`: seconds a saved full-output file exists before it is deleted (default: 600).
- `persist_shell_state`: keep the working directory and exported variables between `!` commands (default: true). POSIX shells only.
- `colour_output`: ask child programs for colour output and render ANSI colour in the output box (default: true).

## Shell state

- With `persist_shell_state: true`, a `cd` or `export` in one `!` command applies to the next `!` command.
- `!!` commands do not keep state. They run in a new process.
- `terminal:run` in the command line interface does not keep state.
- A command that calls `exit`, or that times out, does not update the saved state.
- PowerShell does not keep state. Set `persist_shell_state: false` to turn the feature off.

## Tab completion

- In the command center, type `!` and press Tab to complete command names from `PATH` and shell builtins (`cd`, `exit`, `export`, `unset`).
- After the first word, Tab completes file and folder names relative to the saved working directory. Folders end with `/`. Names that start with `.` are shown only when you type `.`.

## Output format

- Plain output shows as terminal text with its colours.
- A fenced block tagged `markdown` or `md` shows as formatted Markdown. Use it when a command prints Markdown.
- A fenced block with another tag, for example `python`, shows with syntax highlighting.
- A fence with no tag, or with `ansi`, `sh`, `bash`, `console`, or `terminal`, shows as terminal text.
- An unclosed fence shows as plain text.

## Colour

- `colour_output` sets `FORCE_COLOR=1` and `CLICOLOR_FORCE=1` in the child process. Only programs that read these variables use colour.
- GNU `ls` does not read these variables. Use `ls --color=always` to force colour.
- The output box shows ANSI colour codes as styled text. Other escape sequences, for example cursor moves, are removed.

## Notes

- Commands run in the configured `shell` (default: `/bin/sh -c` on POSIX, `powershell -NoProfile -Command` on Windows). Set `shell` to change it, for example `bash -l` or `pwsh`.
- The terminal window is visible by default under the workspace. It shows "No output yet." until a `!!` command or `show_bang_in_terminal` output replaces that text.
- Each command runs in its own black box. `!` output uses a magenta border. `!!` output uses a cyan border.
- Each box starts with a `> <command>` header and ends with a colored status line.
- Long output collapses to the last `output_preview_lines` lines. The box shows `Output truncated. Full output: <path>`. Open that file to read the full output. The file is deleted after `output_file_ttl_seconds`.
- The `ctrl+o: expand/collapse` hint shows at the bottom of a box only when its output is truncated. Press `ctrl+o` to expand or collapse all boxes.
- The terminal window is read-only. Select text and copy it with the normal terminal copy keys.
