# TUI Runtime

The BRAVE TUI is a terminal application. It runs a workspace with a command center at the bottom. Extensions add screens, slash commands, prompts, and workflows to it.

This page explains how extensions use the TUI. For each class and function, see the [TUI SDK reference](tui-sdk-reference.md). For markup, see the [BSML syntax reference](../bsml.md). For the built-in components, see the [component catalog](tui-component-catalog.md).

## Parts of the Workspace

| Part | Purpose |
|---|---|
| Workspace | The main area. It shows the screens that extensions open. |
| Command center | The input line at the bottom. You type commands and prompts here. |
| Suggestions | A list under the command center. It shows matching commands while you type. |
| Bottom panel | An output area. Extensions write text here. Press `ctrl+o` to expand it. |
| Sessions sidebar | A side panel that lists sessions. Press `ctrl+r` to show or hide it. |
| Footer | Shows key hints and the help text for the selected command. |

## How an Extension Reaches the TUI

An extension gets the SDK object `sdk` when it loads. Each namespace on `sdk` is a part of the TUI runtime.

| Namespace | Use it to |
|---|---|
| `sdk.runtime` | Open screens, show panels, and read or set the command center. |
| `sdk.commands` | Register slash commands. |
| `sdk.workflow` | Run a workflow definition. |
| `sdk.events` | Subscribe to and publish runtime events. |
| `sdk.notifications` | Push and read notifications. |
| `sdk.status` | Set status text and icons. |
| `sdk.surfaces` | Mount and unmount surfaces. |
| `sdk.state` | Store values for one extension. |
| `sdk.shared` | Store encrypted shared files. |
| `sdk.breadcrumbs` | Track navigation history. |
| `sdk.artifacts` | Create and promote workflow artifacts. |
| `sdk.capabilities` | Register and call capabilities. |
| `sdk.devtools` | Write log entries. Present only when the devtools SDK imports. |

Do not call a runtime method on `sdk` directly.
Call it through `sdk.runtime`, for example `sdk.runtime.open_workspace_screen(...)`.

## Open a Screen

Call `sdk.runtime.open_workspace_screen` to show a BSML screen in the workspace.

```python
sdk.runtime.open_workspace_screen(
    screen_id="profile",
    bsml_path=Path("screens/profile.bsml"),
    tcss_path=Path("screens/profile.tcss"),
    model={"user_name": "Ana"},
    on_event=handle_profile_event,
    key_bindings=None,
)
```

Rules for the call:

1. Give a `bsml_path` that points to a BSML file.
2. Give a `tcss_path` that points to a TCSS stylesheet.
3. Write `${key}` in the BSML file for each value that the model supplies.
4. Give a `model` value for every `${key}` placeholder. A missing value raises `ValueError`.
5. Use JSON-safe values in the model. The host XML-escapes each value.
6. Raises `RuntimeError` when the runtime has no workspace.

The host calls `on_event(element_id, payload)` for each event from the screen.
The payload is a dict with the keys `event` and `value`.
When the screen closes, the host calls `on_event` once with the element id `""` and the event `"closed"`.

Use these related calls:

| Call | Effect |
|---|---|
| `update_workspace_screen(screen_id, model)` | Fills the screen again with new values. |
| `close_workspace_screen(screen_id)` | Closes the screen. |
| `show_workspace_markdown_page(title, markdown, next_command="", previous_command="")` | Shows Markdown text as a page. |
| `show_workspace_layout_page(title, layout, next_command="", previous_command="")` | Shows a layout as a page. |
| `open_input_form_popup(schema, on_done, validator=None)` | Shows a form popup. `on_done` receives a dict, or `None` when the user cancels. |
| `show_bottom_panel(title, text)` | Shows text in the bottom panel. |
| `append_bottom_panel(header, body, footer="", ...)` | Adds a block to the bottom panel. |
| `hide_bottom_panel()` | Hides the bottom panel. |

The `${key}` placeholder is a different syntax from the `{{ name }}` syntax of template files.
See the [BSML syntax reference](../bsml.md#binding-layers).

## Commands and the Command Center

Commands start with `/`.
An extension adds a command with `sdk.commands.register`:

```python
sdk.commands.register(
    "/profile:open",
    description="Open the profile screen",
    handler=open_profile,
    allow_when_locked=False,
    man_page="",
)
```

A handler receives the app and the list of words after the command name.
A handler returns a string or `None`.

### Routing order

When you press Enter in the command center, the workspace routes the text in this order:

1. The session listener, when one is active.
2. An input prefix. An extension registers it with `register_input_prefix`.
3. An inline prefix. An extension registers it with `register_inline_prefix`.
4. `?` shows the general help.
5. `<command>:?` shows the help for one command.
6. A slash command.

A word without a leading `/` runs as a slash command.
The workspace splits the rest of the line on spaces. Each part becomes one argument.

The command center clears its input after each run.

Messages for routing errors:

| Case | Message key |
|---|---|
| The command name is not registered. | `workspace-command-unknown` |
| The command is blocked in locked mode. | `workspace-command-blocked-locked` |

When the command center is read-only, the workspace ignores input.
Use `sdk.runtime.set_command_center_read_only(True)` to make it read-only.

### Locked mode

Locked mode blocks every command that does not set `allow_when_locked=True`.
Set `allow_when_locked=True` only for commands that are safe to run while the workspace is locked.

### Completion

Press `Tab` to complete the command under the cursor.
Press `Up` and `Down` to move through suggestions. The footer shows `command: description` for the selected item.
Press `Escape` to hide the suggestions.

Extensions add completion with:

| Call | Use |
|---|---|
| `register_completion_provider(provider)` | Return completion items for a command token. |
| `register_prefix_completer(prefix, completer)` | Return `(value, description)` pairs for a prefix. |

Not verified on a live host: live path autocomplete for file paths in a command.

## Workflows

Use `sdk.workflow.run(definition, context=None)` to run a `WorkflowDefinition`. The call is asynchronous.

The workflow runtime emits these events in order:

| Event | When |
|---|---|
| `workflow.started` | The workflow starts. |
| `step.entered` | A step starts. |
| `step.input_required` | A step with capability `input.required` starts. The event carries `schema`. |
| `capability.requested` | A step asks for a capability. |
| `step.completed` | A step finishes. The event carries `output`. |
| `step.failed` | A step fails. The event carries `error`. |
| `workflow.failed` | The workflow fails. |
| `workflow.cancelled` | The user cancels the workflow. |
| `workflow.completed` | The workflow finishes. |

The runtime checks for cancel before each step.
The output of each step merges into the workflow context.

The workspace app also calls these hooks: `workflow_started`, `workflow_step`, and `workflow_finished`.

Workflow states are `RUNNING`, `WAITING`, `INPUT`, `CANCELLED`, `FAILED`, and `COMPLETED`.

### Step type

Each step declares `owner_extension`. The SDK `StepDef` class has this field. Its signature is `StepDef(id, capability, owner_extension, payload, timeout_seconds=None)`.
Not verified on a live host: whether a workflow built from `brave_tui_sdk.StepDef` runs end to end.

Not verified on a live host:

- How a `WorkflowDefinition` appears as a slash command.
- How the workflow panel shows each step.
- Payload delivery when a workflow runs in a live TUI.

## Keyboard Model

| Key | Action |
|---|---|
| `F1` | Show command help. |
| `Tab` | Complete the command under the cursor. |
| `Up` | Select the previous suggestion or command. |
| `Down` | Select the next suggestion or command. |
| `Enter` | Run the text in the command center. |
| `Escape` | Hide the suggestions. |
| `Ctrl+O` | Expand or collapse the bottom panel. |
| `Ctrl+R` | Show or hide the sessions sidebar. |
| `Ctrl+E` | Open the prompt editor. |
| `p` | Show the previous workspace. Works when the focus is not on an input. |
| `n` | Show the next workspace. Works when the focus is not on an input. |
| `F2`, `Ctrl+D` | Sidebar keys. Work when the sidebar shows and the command input has focus. |
| `Ctrl+C`, `Ctrl+X`, `Ctrl+V` | Copy, cut, and paste in editable inputs. |

Not verified on a live host: the Previous and Next buttons. The `p` and `n` keys work only while the buttons show.

## Limits

1. A live terminal owns the keyboard while it runs. The app shortcuts stop working, including `Ctrl+Q` for quit. Exit the live terminal first.
2. A read-only command center ignores all input.
3. A screen can use only the BSML tags and attributes in the [BSML syntax reference](../bsml.md).
4. A TCSS file must pass `validate_stylesheet`. Call `style_contract()` to read the rules.
5. Workflow payload delivery at run time is not verified on a live host.
6. The checkbox form kind in the input form popup is not verified on a live host.

## What Was Not Verified

This review read the source code. No live TUI session ran. These items need a live host check:

| Item | Reason |
|---|---|
| Payload delivery when a workflow runs | No live workflow run was made. |
| Previous and Next navigation | The buttons depend on the rendered layout. |
| Live path autocomplete | No live input session was run. |
| Checkbox form kind | No live popup was opened. |
| Workflow panel layout | The rendered panel was not inspected. |
