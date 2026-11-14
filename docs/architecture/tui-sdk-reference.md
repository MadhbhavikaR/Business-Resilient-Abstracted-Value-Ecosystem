# TUI SDK Reference

This page lists the public symbols of the `brave_tui_sdk` package. Each entry gives the purpose and the import path.

Import every symbol from the top-level package unless the entry names another path:

```python
from brave_tui_sdk import TuiExtensionSdk, UIEvent, StepDef
```

For the runtime behavior of each namespace, see the [TUI runtime](tui.md) page. For markup, see the [BSML syntax reference](../bsml.md). For the built-in components, see the [component catalog](tui-component-catalog.md).

Scope of this page: the names exported from `brave_tui_sdk` and the methods of the namespace classes. Other module-level names are not listed here.

## Extension Entry Point

| Symbol | Import path | Purpose |
|---|---|---|
| `TuiExtensionSdk` | `brave_tui_sdk` | The `sdk` object that an extension receives. It groups the namespaces listed below. Construct it with the runtime and an optional owner. |

Do not call runtime methods on `TuiExtensionSdk` directly.
Call them through `sdk.runtime`. A direct call raises `AttributeError`. The message names the correct path.

## Namespaces

Each namespace is an attribute of `TuiExtensionSdk`.

### `sdk.commands`: `TuiSdkCommands`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `register(command, description="", handler=None, allow_when_locked=False, man_page="")` | Register a slash command. The handler receives `(app, args)` and returns a string or `None`. |
| `complete(query, locked_mode=False, limit=8)` | Return matching command names. |

### `sdk.capabilities`: `TuiSdkCapabilities`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `register(extension_id, capability, handler)` | Register a capability handler. |
| `invoke(capability, payload)` | Call a capability and return a dict. |

### `sdk.events`: `TuiSdkEvents`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `subscribe(event_type, handler)` | Subscribe to an event type. The handler receives an `EventEnvelope`. Returns a function that unsubscribes. |
| `publish(source_extension, event_type, payload=None, workflow_id=None, step_id=None)` | Publish an event. This method is asynchronous. |

### `sdk.surfaces`: `TuiSdkSurfaces`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `mount(descriptor, host, workflow_id=None)` | Mount a surface described by a `SurfaceDescriptor`. |
| `unmount(surface_id)` | Remove a mounted surface. |
| `list_mounted_ids()` | Return the ids of mounted surfaces. |

### `sdk.status`: `TuiSdkStatus`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `set(extension_id, slot, text, priority=0, context="global")` | Set status text in a slot. |
| `clear(extension_id, slot=None)` | Clear one slot, or all slots of the extension. |
| `set_icon(extension_id, icon_id, icon, value, tooltip, active=True, priority=0, context="global")` | Set a status icon. |
| `clear_icon(extension_id, icon_id=None)` | Clear a status icon. |

### `sdk.notifications`: `TuiSdkNotifications`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `push(severity, source, text, action_command=None)` | Add a notification. Severity is `info`, `success`, `warning`, or `error`. Returns the notification id. |
| `list()` | Return the notifications. |
| `mark_read(id)` | Mark a notification as read. |
| `mark_unread(id)` | Mark a notification as unread. |

### `sdk.artifacts`: `TuiSdkArtifacts`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `create(workflow_id, name, content)` | Store workflow output. `content` is `bytes`. Returns the artifact id. |
| `list_ids(workflow_id)` | Return the artifact ids of a workflow. |
| `promote(workflow_id, artifact_id, target_name=None)` | Copy an artifact to a file. Returns a `Path`. |

### `sdk.state`: `TuiSdkState`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `set(extension_id, key, value)` | Store a value for an extension. |
| `get(extension_id, key, default=None)` | Read a stored value. |
| `clear(extension_id, key=None)` | Remove one stored value, or all values of the extension. |

### `sdk.breadcrumbs`: `TuiSdkBreadcrumbs`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `create(*segments, payload=None)` | Create a breadcrumb trail. |
| `push(segment, payload=None)` | Add a segment. |
| `back()` | Move to the previous segment. |
| `jump_to(index)` | Move to a segment by index. |
| `payload_for(index)` | Read the payload of a segment. |
| `segments` | Read the segment names. |

### `sdk.workflow`: `TuiSdkWorkflow`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `async run(definition, context=None)` | Run a `WorkflowDefinition`. Returns the workflow result. |

Not verified on a live host: the run result for every step type. See the known gap for `StepDef` in the [TUI runtime](tui.md#known-gap-sdk-step-type).

### `sdk.shared`: shared files

Reach this namespace only as `sdk.shared`. The class is not exported from `brave_tui_sdk`.

| Method | Purpose |
|---|---|
| `put(name, data)` | Store `data` (`bytes`) as a new encrypted version of `name`. Returns a `Path`. |
| `get(name)` | Read the newest version of `name` as `bytes`. |

Both methods raise `RuntimeError` when the extension has no owner.

### `sdk.runtime`: `TuiSdkRuntime`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `spawn(name, source_extension, worker, *, persistent=False)` | Start a background worker. Returns its id. |
| `async cancel(worker_id)` | Cancel a worker. Returns `True` when the worker stops. |
| `is_running(worker_id)` | Return `True` when the worker runs. |
| `open_workspace_screen(screen_id, bsml_path, tcss_path, model, on_event, key_bindings=None)` | Open a BSML screen. See the [TUI runtime](tui.md#open-a-screen). |
| `update_workspace_screen(screen_id, model)` | Refresh a screen. |
| `close_workspace_screen(screen_id)` | Close a screen. |
| `copy_text_to_clipboard(text)` | Copy text to the clipboard. |
| `open_input_form_popup(schema, on_done, validator=None)` | Show a form popup. `on_done` receives a dict of field values on submit. |
| `close_input_form_popup()` | Close the form popup. |
| `show_workspace_markdown_page(title, markdown, next_command="", previous_command="")` | Show a Markdown page. |
| `show_workspace_layout_page(title, layout, next_command="", previous_command="")` | Show a layout page. |
| `show_command_center()` | Show the command center. |
| `hide_command_center()` | Hide the command center. |
| `register_input_prefix(prefix, handler)` | Handle input that starts with a prefix. The handler receives `(app, raw_text)`. Longer prefixes win. |
| `register_inline_prefix(prefix, handler)` | Handle a prefix inside the input. The handler receives `(app, raw_text, index)`. |
| `register_prefix_completer(prefix, completer)` | Complete a prefix. The completer receives the typed text and returns `(value, description)` pairs. |
| `register_completion_provider(provider)` | Add a completion provider. |
| `set_command_center_text(text)` | Set the text in the command center. |
| `set_command_center_read_only(read_only)` | Make the command center read-only or editable. |
| `show_bottom_panel(title, text)` | Show text in the bottom panel. |
| `append_bottom_panel(header, body, footer="", *, footer_style="dim", preview_lines=None, notice="", accent="cyan")` | Add a block to the bottom panel. |
| `hide_bottom_panel()` | Hide the bottom panel. |
| `start_live_terminal(session, *, on_exit)` | Show a live terminal. The session needs `is_running`, `snapshot()`, `write(bytes)`, `resize(rows, cols)`, and `stop()`. |
| `style_contract()` | Return the TCSS rules as a dict. |
| `validate_stylesheet(extension_name, css_text)` | Return a list of problems in a stylesheet. |

Not verified on a live host: the behavior of `start_live_terminal` with a real terminal session.

### Devtools namespace

`sdk.devtools` is present only when `brave_tui_devtools_sdk` imports. See the [TUI devtools](tui-devtools.md) page.

## Markup Classes and Functions

| Symbol | Import path | Purpose |
|---|---|---|
| `parse_markup(markup, registry)` | `brave_tui_sdk` | Parse BSML text into a list of `UINode` items and strings. The registry validates the tags. |
| `MarkupParser(registry)` | `brave_tui_sdk` | The parser class behind `parse_markup`. Call `parse(markup)`. |
| `MarkupError` | `brave_tui_sdk` | The error that the parser and validator raise. |
| `UINode` | `brave_tui_sdk` | One element of a parsed document. |
| `BsmlSchemaValidator` | `brave_tui_sdk` | Checks a document against the schema. Use `validate_runtime_document` for runtime markup. |
| `ComponentRegistry` | `brave_tui_sdk` | Maps tag names to component specs. Methods: `register`, `get`, `require`, `copy`, `tags`. |
| `ComponentSpec` | `brave_tui_sdk` | Describes one tag and the factory that builds its widget. |
| `BuiltinComponentRegistryFactory` | `brave_tui_sdk.app.builtin_components` | Builds the registry of the 91 built-in tags with `create_default_registry()`. |

## Templates and Screens

| Symbol | Import path | Purpose |
|---|---|---|
| `BsmlTemplateEngine(screens_root)` | `brave_tui_sdk` | Renders template files. Methods: `render_component(relative_file, context)` and `render_template(relative_file, context)`. |
| `BsmlTemplateError` | `brave_tui_sdk` | Raised when a template is invalid or a binding is missing. |
| `RenderedBsmlComponent` | `brave_tui_sdk` | The result of `render_component`. It has `tag`, `text`, and `attrs`. |
| `BsmlScreenContract` | `brave_tui_sdk` | Loads the BSML and TCSS files of a screen. Build it with `from_screen_file`. Methods read element text and attributes by id. |
| `BraveApp` | `brave_tui_sdk` | A Textual app. It builds the screen from BSML and TCSS. |

## Workflow and Surface Types

| Symbol | Import path | Purpose |
|---|---|---|
| `StepDef(id, capability, owner_extension, payload, timeout_seconds=None)` | `brave_tui_sdk` | One workflow step. |
| `WorkflowDefinition(id, command, steps)` | `brave_tui_sdk` | A slash command that runs an ordered list of steps. |
| `SurfaceDescriptor(id, owner_extension, title, kind, lifetime, min_width=40, min_height=8, focusable=True)` | `brave_tui_sdk` | Describes a surface slot. |
| `LIFETIME_STEP`, `LIFETIME_WORKFLOW`, `LIFETIME_PERSISTENT`, `LIFETIME_OVERLAY`, `LIFETIME_MODAL` | `brave_tui_sdk` | Lifetime values for a surface. |
| `EventEnvelope.create(event_type, source_extension, payload=None, workflow_id=None, step_id=None, execution_id=None, schema_version=1)` | `brave_tui_sdk` | Build an event with workflow ids. |
| `UIEvent(name, element_id, value=None)` | `brave_tui_sdk` | An event from a BSML element. See the [BSML syntax reference](../bsml.md#what-the-host-receives). |
| `BreadcrumbState(*segments, payload=None)` | `brave_tui_sdk` | Tracks navigation segments and payloads. |

## Not Verified on a Live Host

| Item | Reason |
|---|---|
| Surface mounting and unmounting | No live surface was mounted. |
| Live terminal sessions | No terminal session was run. |
| Clipboard copy | No clipboard test ran. |
