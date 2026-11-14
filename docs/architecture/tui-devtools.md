# TUI devtools

This page covers two things:

- The devtools SDK. It is the Python package `brave_tui_devtools_sdk`.
- The component playground. It is an example extension that shows each TUI component with its BSML source.

## Devtools SDK

### Import path

```python
from brave_tui_devtools_sdk import TuiSdkDevtools
```

A TUI extension does not create `TuiSdkDevtools` itself.
The TUI SDK creates it and attaches it to the extension SDK object as `sdk.devtools`.
The attachment happens only when the `brave_tui_devtools_sdk` package imports without error.

### Methods

| Method | Returns | Purpose |
| --- | --- | --- |
| `contract()` | `dict` | Return the devtools contract that the runtime publishes. |
| `log(source, message, level="INFO", *, notify=False, action_command=None)` | `str` | Write one log entry. Return the notification ID, or `""` when `notify` is false. |
| `snapshot(*, log_limit=200, notification_limit=200)` | `dict` | Return the current status, icons, notifications, and logs. |

The methods call runtime methods named `devtools_contract`, `publish_devtools_log`, and `devtools_snapshot`.
If the runtime does not provide a method, the SDK returns an empty value: `{}` for `contract()` and `snapshot()`, and `""` for `log()`.
The SDK does not raise an error in that case.
Not verified on a live host: whether a running TUI host always provides these methods.

### Write a log entry

```python
def on_start(sdk):
    sdk.devtools.log("my-extension", "Screen opened", level="INFO")
```

Use `notify=True` to also show a notification in the TUI:

```python
sdk.devtools.log(
    "my-extension",
    "Connection failed. Open the log.",
    level="ERROR",
    notify=True,
    action_command="/my-extension:logs",
)
```

The runtime applies these rules to a log entry:

- The `level` text is changed to upper case. A blank level becomes `INFO`.
- The log logger name is `brave.tui.devtools.<source>`. A blank source becomes `runtime`.
- When `notify` is true, the notification severity follows the level:

| Level | Notification severity |
| --- | --- |
| `ERROR`, `CRITICAL` | `error` |
| `WARNING`, `WARN` | `warning` |
| `SUCCESS` | `success` |
| all other levels, including `DEBUG` | `info` |

### Read a snapshot

```python
data = sdk.devtools.snapshot(log_limit=50, notification_limit=20)
```

`snapshot()` returns a dictionary with these keys:

| Key | Content |
| --- | --- |
| `status` | Each status contribution: `extension_id`, `slot`, `text`, `priority`, `context`. |
| `icons` | Each status icon: `extension_id`, `icon_id`, `icon`, `value`, `tooltip`, `active`, `priority`, `context`. |
| `notifications` | The notification list, cut to `notification_limit`. |
| `logs` | The log list, cut to `log_limit`. |
| `workflow_active` | Always `False` in the current runtime code. |
| `unread_notifications` | The number of unread notifications. |

Limits:

- The runtime uses a default of 200 for `log_limit` and `notification_limit`.
- The runtime limits each value to a range from 1 to 2000. A value outside the range is set to the nearest limit.
- The SDK method passes the value to the runtime without a range check.

### Read the contract

```python
sdk.devtools.contract()
```

The runtime returns this structure:

```text
{
  "version": "1",
  "namespaces": ("logs", "notifications", "status", "workflow"),
  "methods": ("contract", "log", "snapshot"),
  "limits": {
    "default_log_limit": 200,
    "default_notification_limit": 200,
    "max_log_limit": 2000,
    "max_notification_limit": 2000,
  },
}
```

The contract lists the namespace `workflow`. The `TuiSdkDevtools` class has no method for it. Use `snapshot()["workflow_active"]` to read workflow state. That value is always `False` in the current runtime code.

## Component playground

### What it is

The component playground is the example extension at `examples/extensions/component-playground`.
It is not part of the devtools SDK package.
It shows one page for each component type. Each page has a rendered preview and the source for that preview.

Read the extension guide in [examples/extensions/component-playground/docs/README.md](../../examples/extensions/component-playground/docs/README.md).

### What a component page shows

Each component page has two panes:

- **Left pane:** a set of usecases. Each usecase has a rendered preview and a run action.
  Each component page has a `baseline` usecase, which shows the default behavior, and a `variant` usecase, which shows a different configuration.
- **Right pane:** the source for the usecase. It shows the BSML, the TCSS, the Python logic, and the event payloads.

The `demo` command opens an interactive form for one usecase.
Field feedback uses these colors:

- Red: a validation error. The form does not submit.
- Yellow: a warning.
- Green: a suggestion or tooltip.

Use cases come from `examples/shared`. The playground imports them. The playground does not own them.

### Commands

The playground registers these commands in the TUI command center. All commands run while the workspace is locked.

| Command | Purpose |
| --- | --- |
| `/component-playground:overview` | Open the extension overview in the workspace. |
| `/component-playground:snippets` | List the snippet keys. |
| `/component-playground:snippet <key>` | Show one snippet with its preview and source. Without a key, the default `snippet` setting is used. |
| `/component-playground:components` | Show the component showcase. |
| `/component-playground:playground` | Open the one-page-per-component showcase at the first page. |
| `/component-playground:next` | Open the next component page. |
| `/component-playground:prev` | Open the previous component page. |
| `/component-playground:demo <component> <usecase>` | Open the interactive form for one usecase. Example: `demo input basic`. |

In the playground page, press `p` for the previous page and `n` for the next page.
These keys work only when focus is not in an input field.

### Settings

The `config.yaml` file sets these defaults:

| Setting | Default | Purpose |
| --- | --- | --- |
| `greeting` | `Hello, {name}! Welcome to BRAVE SDK.` | Greeting text for CLI output. It must contain `{name}`. |
| `name` | `extension developer` | Name that CLI and TUI messages use. |
| `times` | `2` | Number of greeting messages in CLI mode. |
| `snippet` | `status-footer` | Snippet key for `/component-playground:snippet` without a key. |

### Run the playground in the TUI

Run this command from the repository root:

```bash
./bin/brave.sh -- examples/extensions/component-playground
```

Then type one of these commands in the command center:

```text
/component-playground:playground
/component-playground:demo input basic
```

Not verified on a live host.
The launcher code passes the extension path to the TUI launcher.
This documentation does not confirm that the TUI loads and shows the pages.

### Run the playground from the CLI

Run this command from the repository root:

```bash
./bin/brave-cli.sh exec --extension ./examples/extensions/component-playground component-playground:components
```

The command prints one or more `component.playground.message` items and one `component.playground.report` item when no TUI service is available.
Add `--json` for a JSON envelope.

Not verified on a live host.
In an interactive terminal, the master key mode `auto` asks for a password.
In a headless run, the command fails with this message until you set `BRAVE_MASTER_KEY` and `BRAVE_MASTER_KEY_MODE=env`, or pass `--master-key-mode managed`.
This page does not show how to set those values, because they hold secrets.

### Known version mismatch

The extension manifest in `extension.yaml` sets `version: "3.1.0"`.
The Python class sets `version="3.0.0"`.
A human must choose the correct version and align the two files.

## Related pages

- [TUI runtime](tui.md): how the TUI opens screens and routes commands.
- [TUI SDK reference](tui-sdk-reference.md): all public symbols in `brave_tui_sdk`.
- [TUI component catalog](tui-component-catalog.md): the components that the playground shows.
- [BSML reference](../bsml.md): the markup syntax.
