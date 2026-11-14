# BRAVE: Business Resilient Abstracted Value Ecosystem

BRAVE is a Python-based, extensible data management platform built around the foundational idea of providing easy and best user experience by abstracting the complexities behind the scenes.

BRAVE being an extendable platform with very generic foundation, capabilities are provided by independently developed extensions that communicate with other extensions to perform your work. The Engine discovers extensions, validates prerequisites, resolves dependencies, and executes them in dependency-safe order.

The TUI runs in hybrid interaction mode by default: keyboard and mouse are both supported.

Use slash commands from the command center. Typing `/` opens suggestions immediately. Use `Up/Down` to move through suggestions, `Tab` to insert, and press `Enter` to run.

## Keyboard Shortcuts

- `Ctrl+R` shows or hides the sessions sidebar. Use the search box to filter, `Up/Down` to move, `F2` to rename the highlighted session, `Ctrl+D` (twice) to delete it, `Enter` to switch, and `Esc` to return to the command input.
- `Ctrl+E` opens the prompt editor. It is a multi-line text area. Press `Ctrl+S` to send the text to the command input, or `Esc` to cancel. The command input is one line, so line breaks become spaces.
- `Ctrl+O` expands or collapses output boxes in the bottom panel.
- Type `@` followed by part of a file or folder name to open a fuzzy file list. Press `Tab` or `Enter` to insert the path. Hidden files appear only when the text after `@` starts with `.`.

## Command Naming Convention

Use namespaced slash commands to make ownership explicit:

- Session lifecycle: `/session:<command>`. A session saves the bottom-panel transcript, command history, the last open screen, any running or saved workflow, and the state of each registered extension (for example the shell folder and environment). Leave a session at any time and return to it later.
- TUI runtime commands: `/tui:<command>`.
- Auth commands: `/auth:<command>`.
- Extension management: `/extension:<command>`.

Backward-compatible short aliases still exist for common commands (`/cancel`, `/retry`, `/login`, and others), but namespaced forms are recommended.

## Core Help

- `?` opens this global help popup.
- `/command:?` opens the detailed manual for one command.
- `/help` and `/tui:help` open global help from the command runner.

## Workflow Commands

Workflows run inside a session. There is no separate workflow command namespace.

- While a workflow runs, the command center is locked. Only safe commands such as `/session:cancel`, `/session:list`, and `/status` work.
- `/session:cancel` stops a running workflow before its next step, or clears a saved one.
- `/session:retry` re-runs the saved command from its first step.

## Session Commands

Sessions keep your work between visits. Each session stores the bottom-panel transcript, command history, shell folder, and shell environment. Session payloads are encrypted with the master key. The session list is not encrypted.

- `/session:list` opens the session list: a table with search, switch, and rename. The active session is marked with `*`. `Ctrl+R` does the same.
- `/session:current` shows the active session.
- `/session:new [name]` saves the current session and starts a new one in the current folder.
- `/session:switch <id, name, or unique id prefix>` saves the current session and restores the target.
- `/session:rename <ref> <new name>` renames a session.
- `/session:delete <ref> confirm` deletes a session. The `confirm` word is required.

Without an unlocked master key, `/session:current`, `/session:new`, and `/session:rename` still work. `/session:list`, `/session:switch`, and `/session:delete` need the unlocked key. Unlock the key with `/login <master-key>` and run the command again.

## Runtime Commands

- `/tui:status` shows runtime health, the active session, and the unread notification count.
- `/status:threads` shows a table of runtime workers and OS threads with source, status, thread id, start time, elapsed time, last event, and error.
- `/logs` opens the in-memory runtime activity stream (status/notification/events) for this TUI session; press `D` to toggle detailed file logs.
- `/notifications` opens the notifications table with row-level read toggles and action commands.
- `/login <provider>` triggers provider auth using the auth extension.
- `/login <master-key> [confirm-master-key]` unlocks secret access for this session.
- `/extensions:list` shows installed extension metadata.
- `/extension:settings [extension-name]` opens extension settings and overrides (`general` is built in for framework settings).
- `/extension:set <name> <key> <value>` writes one persisted extension setting override.
- `/extension:reset <name> <key>` removes one persisted extension setting override.
- `/extension:disable <name>` disables an extension and restarts the TUI.
- `/extension:enable <name>` enables a previously disabled extension and restarts the TUI.
- `/extension:remove <name> [keep-settings|purge]` removes extension sources and restarts the TUI.
- `/extension:install <local:path|git:url|pypi:package>` performs one-shot install into managed BRAVE home storage and hot-loads it into the live TUI when possible. Prefer `pypi:`/`git:` in committed extension manifests; reserve `local:` for local development/testing installs.
- `/updates:install <cli|extension> ...` applies one update action from update notifications.
- `/quit` exits the TUI shell.

## Input Forms

Some commands open a form in the command center. Use `Tab` to move between fields.

- Use the add button to add a key, value, and type row. Use the remove button to delete a row.
- Set the type of a row to `password` to mask its value on screen.
- Leave a row empty to skip it. A row with a value and no key shows the error `every row needs a key`.
- Use each key only once. A repeated key shows the error `duplicate key '<key>'`.

## See Also

- [Status Command](status.md)
- [Status Threads Command](status-threads.md)
- [Logs Command](logs.md)
- [Cancel Command](session-cancel.md)
- [Help Command](help.md)
- [Quit Command](quit.md)
- [Login Command](login.md)
- [Retry Command](session-retry.md)
- [Session List Command](session-list.md)
- [Session Current Command](session-current.md)
- [Session New Command](session-new.md)
- [Session Switch Command](session-switch.md)
- [Session Rename Command](session-rename.md)
- [Session Delete Command](session-delete.md)
- [Notifications Command](notifications.md)
- [Extensions List Command](extensions-list.md)
- [Extensions Install Command](extensions-install.md)
- [Updates Install Command](updates-install.md)
- [Extensions Settings Command](extensions-settings.md)
- [Extensions Set Command](extensions-set.md)
- [Extensions Reset Command](extensions-reset.md)
- [Brave Add Command](brave-add.md)
- [Extensions Disable Command](extensions-disable.md)
- [Extensions Enable Command](extensions-enable.md)
- [Extensions Remove Command](extensions-remove.md)
- [Reload Command](reload.md)
