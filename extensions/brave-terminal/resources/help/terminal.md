# Terminal

The terminal extension runs shell commands from the command center.

## Commands

| Input | Behaviour |
|---|---|
| `!<command>` | Runs the command. Replaces the command-center text with the output on one line. Publishes the output to the `terminal.output` bus channel. Shows the output in the bottom panel when `show_bang_in_terminal` is true. |
| `<text> !<command>` | Runs the command when `!` follows a space anywhere in the line. Replaces only `!<command>` with the output, for example `/command !date` becomes `/command <date output>`. The line is not run. `!!` is not supported mid-line. |
| `!!<command>` | Runs the command only when its program is allowed. Allowed programs run in a live terminal in the bottom panel. The command center is hidden until the program exits. Press `ctrl+q` to leave the terminal. A program is allowed when it is in `interactive_commands` (default: `pi`) or when you added it with `/terminal:allow`. Any other command shows a notice and does not run. |

## Settings

- `ttl_seconds`: seconds a `!` entry stays on the bus channel.
- `interactive_commands`: programs that `!!` runs in a live terminal (default: `pi`).
- `block_timeout_seconds`: maximum run time for the `terminal:run` command line command.

## Allowed programs

- Run `/terminal:allow <program>` to allow a program for `!!`. Example: `/terminal:allow copilot`.
- Run `/terminal:disallow <program>` to remove a program that you allowed.
- Allowed programs are saved in `terminal-interactive-commands.json` in `BRAVE_HOME`.
- A program from `interactive_commands` stays allowed. Remove it from `config.yaml` to block it.
- `!` commands do not check the list. They always run captured.
- `show_bang_in_terminal`: show `!` output in the bottom panel too.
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
- PowerShell never keeps state.

## Tab completion

- In the command center, type `!` and press Tab to complete command names from `PATH` and shell builtins (`cd`, `exit`, `export`, `unset`).
- After the first word, Tab completes file and folder names relative to the saved working directory. Names that start with `.` appear only when the typed word starts with `.`.

## Output format

- Plain output shows as terminal text with its colours.
- A fenced block tagged `markdown` or `md` shows as formatted Markdown. Use it when a command prints Markdown.
- A fenced block with another tag, for example `python`, shows with syntax highlighting.
- A fence with no tag, or with `ansi`, `text`, `txt`, `shell`, `sh`, `bash`, `console`, or `terminal`, shows as terminal text.

## Colour

- `colour_output` sets `FORCE_COLOR=1` and `CLICOLOR_FORCE=1` in the child process. Only programs that read these variables use colour.
- The output box shows ANSI colour codes as styled text. Other escape sequences, for example cursor moves, are removed.

## Notes

- Commands run in the configured `shell` (default: `/bin/sh -c` on POSIX, `powershell -NoProfile -Command` on Windows). Set `shell` to change it, for example `bash -l` or `pwsh`.
- The bottom panel shows "No output yet." until a `!!` command or `show_bang_in_terminal` output replaces that text.
- Each command runs in its own box. `!` output uses a magenta accent. `!!` output uses a cyan accent.
- Each box starts with a `> <command>` header and ends with a status line.
- Long output collapses to the last `output_preview_lines` lines. The box shows `Output truncated. Full output: <path>`. Open that file to read the full output. The file is deleted after `output_file_ttl_seconds`.
- The `ctrl+o: expand/collapse` hint shows at the bottom of a box only when its output is truncated. Click a box, or press `ctrl+o`, to expand or collapse that box only. With no selected box, `ctrl+o` acts on the newest box. Drag across a box to select its text.
- The `copy` control above a box copies the whole box to the system clipboard. If the system clipboard is not available, the box text goes to the terminal clipboard and a warning shows.
