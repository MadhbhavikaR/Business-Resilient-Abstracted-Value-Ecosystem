# BRAVE: Business Resilient Abstracted Value Ecosystem

BRAVE is a Python-based, extensible data management platform built around the foundational idea of providing easy and best user experience by abstracting the complexities behind the scenes.

BRAVE being an extendable platform with very generic foundation, capabilities are provided by independently developed extensions that communicate with other extensions to perform your work. The Engine discovers extensions, validates prerequisites, resolves dependencies, and executes them in dependency-safe order.

The TUI runs in hybrid interaction mode by default: keyboard and mouse are both supported.

Use slash commands from the command center. Typing `/` opens suggestions immediately. Use `Up/Down` to move through suggestions, `Tab` to insert, and press `Enter` to run.

## Command Naming Convention

Use namespaced slash commands to make ownership explicit:

- Workflow lifecycle: `/workflow:<command>`.
- TUI runtime commands: `/tui:<command>`.
- Auth commands: `/auth:<command>`.
- Extension management: `/extension:<command>`.

Backward-compatible short aliases still exist for common commands (`/cancel`, `/resume`, `/discard`, `/login`, and others), but namespaced forms are recommended.

## Core Help

- `?` opens this global help popup.
- `/command:?` opens the detailed manual for one command.
- `/help` and `/tui:help` open global help from the command runner.

## Workflow Commands

- `/workflow:cancel` exits locked workflow mode.
- `/workflow:retry` repeats the current workflow step.
- `/workflow:resume` continues from interruption.
- `/workflow:resume:list` opens resumable workflow browser.
- `/workflow:discard <workflow-id> confirm` deletes a resumable workflow.

## Runtime Commands

- `/tui:status` shows runtime health and unread/resumable counters.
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

## See Also

- [Status Command](status.md)
- [Logs Command](logs.md)
- [Cancel Command](cancel.md)
- [Help Command](help.md)
- [Quit Command](quit.md)
- [Login Command](login.md)
- [Retry Command](retry.md)
- [Resume Command](resume.md)
- [Resume List Command](resume-list.md)
- [Discard Command](discard.md)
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
