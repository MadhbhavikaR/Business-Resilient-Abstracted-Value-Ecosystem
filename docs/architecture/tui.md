# TUI Runtime

The BRAVE TUI is a terminal application. It runs a workspace with a command center at the bottom. Extensions add screens, slash commands, prompts, and workflows to it.

This page explains how extensions use the TUI. For each class and function, see the [TUI SDK reference](tui-sdk-reference.md). For markup, see the [BSML syntax reference](../bsml.md). For the built-in components, see the [component catalog](tui-component-catalog.md).

## Parts of the Workspace

| Part | Purpose |
|---|---|
| Workspace | The main area. It shows the screens that extensions open. |
| Command center | The input line at the bottom. You type commands and prompts here. |
| Suggestions | Completion matches for the command center input. |
| Bottom panel | An output area. Extensions write text here. New boxes append at the bottom. Streamed updates change only the newest box, so the panel does not redraw. Press `Ctrl+O` to expand it. Click `⧉ copy` above a box to copy that box as plain text. |
| Sessions sidebar | A side panel that lists sessions. Press `Ctrl+R` to show or hide it. |

## How an Extension Reaches the TUI

An extension gets the SDK object `sdk` when it loads. Each namespace on `sdk` is a part of the TUI runtime.

| Namespace | Use it to |
|---|---|
| `sdk.runtime` | Open screens, show panels, and read or set the command center. |
| `sdk.commands` | Register slash commands. |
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

A TUI extension must support CLI. A CLI-only extension can omit TUI.

## Open a Screen

Call `sdk.runtime.open_workspace_screen` to show a BSML screen in the workspace.

```python
sdk.runtime.open_workspace_screen(
    screen_id="profile",
    bsml_path="screens/profile.bsml",
    tcss_path="screens/profile.tcss",
    model={"user_name": "Ana"},
    on_event=handle_profile_event,
    key_bindings=None,
)
```

Rules for the call:

1. Give a `bsml_path` string that points to a BSML file.
2. Give a `tcss_path` string that points to a TCSS stylesheet.
3. Write `${key}` in the BSML file for each value that the model supplies.
4. Give a `model` value for every `${key}` placeholder. A missing value raises `ValueError`.
5. The host XML-escapes each value.
6. The call raises `RuntimeError` when no workspace is active.

The host calls `on_event(element_id, payload)` for each event from the screen.
When the screen closes, the host calls `on_event` with the element id `""` and the event `"closed"`.

After the body is drawn, the host calls `on_event` with the element id `""` and the event `"ready"`. Bind widgets, such as a `canvas-diagram`, in that callback. A lookup before `"ready"` can fail because the body is not drawn yet.

Use these related calls:

| Call | Effect |
|---|---|
| `update_workspace_screen(screen_id, model)` | Fills the screen again with new values. |
| `close_workspace_screen(screen_id)` | Closes the screen. |
| `show_workspace_markdown_page(title, markdown, next_command="", previous_command="")` | Shows Markdown text as a page. |
| `show_workspace_layout_page(title, layout, next_command="", previous_command="")` | Shows a layout as a page. |
| `open_input_form_popup(schema, on_done, validator=None)` | Shows a form popup. |
| `show_bottom_panel(title, text)` | Shows text in the bottom panel. |
| `append_bottom_panel(header, body, footer="", ...)` | Adds a block to the bottom panel. |
| `hide_bottom_panel()` | Hides the bottom panel. |

The `${key}` placeholder is a different syntax from the `{{ name }}` syntax of template files.
See the [BSML syntax reference](../bsml/syntax.md#binding-layers).

## Markdown Pages With Actions

A markdown page can run commands and open forms.
The user starts each action by clicking a link.
The page does not run anything on its own.

These actions work on workspace pages that `show_workspace_markdown_page` shows.
Help pages do not run them.

### Command links

Write a link with the `brave:` scheme.
The rest of the link is a URL-encoded command line:

```markdown
[Show status](brave:/status%20--verbose)
```

Click the link to run the command.
The browser does not open.

### Form blocks

Write a fenced block with the info string `brave-form`.
The body is a JSON object:

~~~markdown
```brave-form
{
  "title": "Create note",
  "command": "note-create",
  "submit_label": "Create",
  "fields": [{"name": "title", "label": "Title", "kind": "text"}]
}
```
~~~

Rules:

1. Give a `command` string and at least one field.
2. The block shows as a link with the `title`. Click the link to open the form.
3. Use the same field kinds that `open_input_form_popup` accepts.
4. Each field value becomes one argument, in field order.
5. A list value joins with commas. A boolean becomes `true` or `false`. An empty value becomes an empty argument.
6. Submit runs the command with these arguments. Cancel runs nothing.
7. A block with invalid JSON, or without `command` or `fields`, raises `ValueError`. The page does not show.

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

### Routing order

When you press Enter in the command center, the workspace routes the text in this order:

1. The session listener, when one is active.
2. An input prefix. An extension registers it with `register_input_prefix`.
3. An inline prefix. An extension registers it with `register_inline_prefix`.
4. `?` shows the general help.
5. `<command>:?` shows the help for one command.
6. A slash command.

A word without a leading `/` runs as a slash command. The workspace adds the `/`.

The command center clears its input after each run.

Messages for routing errors:

| Case | Message key |
|---|---|
| The command name is not registered. | `workspace-command-unknown` |
| The command is blocked in locked mode. | `workspace-command-blocked-locked` |

### Locked mode

Locked mode blocks every command that does not set `allow_when_locked=True`.
Set `allow_when_locked=True` only for commands that are safe to run while the workspace is locked.

### Completion

Press `Tab` to complete the command under the cursor.
Press `Up` and `Down` to move through suggestions.

Extensions add completion with:

| Call | Use |
|---|---|
| `register_completion_provider(provider)` | Return completion items for a command token. |
| `register_prefix_completer(prefix, completer)` | Return `(value, description)` pairs for a prefix. |

## Harness Questions and Permissions

A harness can ask the user a question or ask to run a tool.
The TUI shows each request as a popup.
The default popup wait is 120 seconds (`popup_wait_seconds`).
The harness ask run limit is 300 seconds.

## Keyboard Model

| Key | Action |
|---|---|
| `F1` | Show command help. |
| `Tab` | Complete the command under the cursor. |
| `Up` | Select the previous suggestion or command. |
| `Down` | Select the next suggestion or command. |
| `Enter` | Run the text in the command center. |
| `Ctrl+O` | Expand or collapse the bottom panel. |
| `Ctrl+Y` | Copy the bottom panel. |
| `Ctrl+R` | Show or hide the sessions sidebar. |
| `Ctrl+E` | Open the prompt editor. |
| `F2` | Rename the selected session in the sessions sidebar. |
| `Ctrl+D` | Delete the selected session in the sessions sidebar. Press it twice. |
| `Ctrl+Q` | Exit a live terminal. |

## Remote Control

A running TUI opens a local control socket at `<brave home>/run/tui-control.sock`. The socket is owner-only (mode 0600 in a 0700 folder). It accepts one JSON request per connection, and the `tui:screen`, `tui:keys`, and `tui:command` commands send these requests. Run `brave exec tui:screen` to read the screen. See [TUI control commands](../../extensions/brave_tui/resources/help/tui-control.md).

## Limits

1. A live terminal owns the keyboard while it runs. Press `Ctrl+Q` to exit it.
2. A screen can use only the BSML tags and attributes in the [BSML syntax reference](../bsml.md).
3. Call `validate_stylesheet` to check a TCSS file. Call `style_contract` to read the rules.

