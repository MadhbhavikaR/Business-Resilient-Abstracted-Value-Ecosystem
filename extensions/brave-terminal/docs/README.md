# Terminal Extension Docs

The terminal extension is the command-center shell bridge. It runs `!<command>` and `!!<command>` input and shows the result in the workspace.

- Help manual (key table and user guide): [resources/help/terminal.md](../resources/help/terminal.md)
- TUI shell hooks used by this extension: [docs/architecture/tui.md](../../../docs/architecture/tui.md)
- Foundational contract: [docs/architecture/foundational-extensions.md](../../../docs/architecture/foundational-extensions.md)

## Behavior

- `!<command>` runs the command. It replaces the command-center text with the output on one line (whitespace collapsed). It publishes the output to the `terminal.output` bus channel. The entry is purged after `ttl_seconds`.
- `!<command>` can also appear inside a line after whitespace. For example, `/command !date` becomes `/command <date output>`. Text before the `!` is kept. The `!` and the rest of the line are the command. The line is not run after the replacement.
- `!!<command>` runs the command and shows the output in the bottom panel. The command center is read-only until the command exits (any exit code) or `block_timeout_seconds` expires. On timeout the process is killed. While the command runs, the active session cannot change (see [sessions.md](../../../docs/architecture/sessions.md)).
- Commands named in `interactive_commands` (default `pi`) run in a live terminal in the bottom panel instead. Keys go to the program. `ctrl+q` ends the live view. The live view has no timeout.
- With `show_bang_in_terminal: true`, `!` output is also shown in the bottom panel.
- Each command renders as a box with padding. `!` uses a magenta accent and `!!` uses a cyan accent.
- Each box starts with a `> <command>` header, shows the output, and ends with a status line (`[exit code N]` or `[timed out after Ns; process killed]`).
- Output longer than `output_preview_lines` collapses to its last lines. The box shows `... N earlier lines hidden` and `Output truncated. Full output: <path>`. The full output is saved to a temp file that is deleted after `output_file_ttl_seconds`.
- The `ctrl+o: expand/collapse` hint appears only on truncated boxes. `ctrl+o` toggles the selected box. Click a box to select it. With no selection, `ctrl+o` toggles the newest box. Drag across a box to select its text.
- Commands run with `/bin/sh -c` on POSIX and `powershell -NoProfile -Command` on Windows by default. Set `shell` to change it, for example `bash -l` or `pwsh`.
- With `persist_shell_state: true` (POSIX), each `!` command starts in the working directory and environment left by the previous `!` command. The state is captured in a temp file after each run. A command that calls `exit`, or that times out, does not update the saved state. `!!` and `terminal:run` never keep state.
- Typing `!` and pressing Tab completes command names (PATH and shell builtins) or, after the first word, file names relative to the saved working directory. Completion is provided through the framework `register_prefix_completer` hook.
- With `colour_output: true`, child processes receive `FORCE_COLOR=1` and `CLICOLOR_FORCE=1`. The output box renders ANSI colour codes. Other escape sequences are removed.
- The `!` and `!!` prefixes register during `provide_services`, after `brave_tui` starts. The purge worker starts on the first `!` or `!!` input, because the engine runs extensions before the TUI event loop exists.

## Settings (`extensions.brave-terminal.*`)

- `ttl_seconds`: lifetime of `!` bus entries in seconds (default: 10). Must be greater than zero.
- `block_timeout_seconds`: maximum run time for `!!` commands in seconds (default: 60). Must be greater than zero. Does not apply to live terminal commands.
- `interactive_commands`: program names (first word of a `!!` command) that run in a live terminal (default: `["pi"]`). POSIX only.
- `output_preview_lines`: output lines shown while a bottom panel entry is collapsed (default: 10). Must be greater than zero.
- `output_file_ttl_seconds`: lifetime of saved full-output files in seconds (default: 600). Must be greater than zero.
- `show_bang_in_terminal`: show `!` output in the bottom panel (default: true).
- `shell`: shell that runs `!` and `!!` commands, with optional arguments (default: empty, which uses `/bin/sh` on POSIX and `powershell` on Windows).
- `persist_shell_state`: keep the working directory and exported variables between `!` commands (default: true). POSIX shells only. `!!` and the command line interface always start a new process.
- `colour_output`: set `FORCE_COLOR=1` and `CLICOLOR_FORCE=1` in child processes, and render ANSI colour in the output box (default: true).

## Capabilities

- Provides: `terminal.shell`, `terminal.output` (bus channel).
- Requires: `brave_tui` (provides `tui.sdk`). Without it the extension registers nothing and logs a warning.
