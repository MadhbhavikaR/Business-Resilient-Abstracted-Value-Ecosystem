# TUI SDK Reference

This page lists the public symbols of the `brave_tui_sdk` package. Each entry gives the purpose and the import path.

Import every symbol from the top-level package unless the entry names another path:

```python
from brave_tui_sdk import TuiExtensionSdk, UIEvent
```

For the runtime behavior of each namespace, see the [TUI runtime](tui.md) page. For markup, see the [BSML syntax reference](../bsml.md). For the built-in components, see the [component catalog](tui-component-catalog.md).

Scope of this page: the names exported from `brave_tui_sdk` and the methods of the namespace classes. Other module-level names are not listed here.

## Extension Entry Point

| Symbol | Import path | Purpose |
|---|---|---|
| `TuiExtensionSdk` | `brave_tui_sdk` | The `sdk` object that an extension receives. It groups the namespaces listed below. |

Call runtime methods through `sdk.runtime`.
Do not call them on `TuiExtensionSdk` directly. A direct call raises `AttributeError`.

## Namespaces

Each namespace is an attribute of `TuiExtensionSdk`.

### `sdk.commands`: `TuiSdkCommands`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `register(command, description="", handler=None, allow_when_locked=False, man_page="")` | Register a slash command. |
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
| `subscribe(event_type, handler)` | Subscribe to an event type. |
| `async publish(source_extension, event_type, payload=None, workflow_id=None, step_id=None)` | Publish an event. |

### `sdk.surfaces`: `TuiSdkSurfaces`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `mount(descriptor, host, workflow_id=None)` | Mount a surface described by a `SurfaceDescriptor`. |
| `unmount(surface_id)` | Remove a mounted surface. |
| `list_mounted_ids()` | Return the set of ids of mounted surfaces. |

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
| `push(severity, source, text, action_command=None)` | Add a notification. Returns the notification id. |
| `list()` | Return the notifications. |
| `mark_read(notification_id)` | Mark a notification as read. Returns `bool`. |
| `mark_unread(notification_id)` | Mark a notification as unread. Returns `bool`. |

### `sdk.artifacts`: `TuiSdkArtifacts`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `create(workflow_id, name, content)` | Store workflow output. `content` is `bytes`. Returns the artifact id. |
| `list_ids(workflow_id)` | Return the artifact ids of a workflow. |
| `promote(workflow_id, artifact_id, target_name=None)` | Copy an artifact to a file. Returns a `Path`. |

### `sdk.canvas`: `TuiSdkCanvas`

Import path: `brave_tui_sdk`

| Method | Purpose |
|---|---|
| `render_mermaid(source, *, direction="source", ascii_only=False, theme="default", zoom="auto", width=None, height=None, arrow_style="filled")` | Render a Mermaid diagram as plain text. Returns a `str` of rows joined by newlines. Raises `ValueError` with a `fix:` line when the source or an option is invalid. Supports flowchart, graph, state, ER, class, sequence, mindmap, architecture-beta, and block-beta diagrams. Timeline, gantt, and kanban render as text-only output. Zoom and direction do not change sequence diagrams. The arrow_style option accepts filled, open, or chevron. |
| `open_viewer(source, *, direction="source", ascii_only=False, theme="default", zoom="auto", width=None, height=None, arrow_style="filled", detail_provider=None)` | Show a Mermaid diagram in the interactive viewer over the active workspace. The optional `detail_provider` resolves selected semantic items into child diagrams or structured inspector fields. The viewer shows breadcrumbs and restores the parent selection and viewport on Escape. The viewer closes with `q` or `Escape`. `width` and `height` set the largest size in cells. Zoom never exceeds them. Raises `ValueError` with a `fix:` line when the source or an option is invalid, before the viewer opens. In a sequence diagram, each message or note is a selectable event. Zoom does not change sequence diagrams. |
| `attach_diagram(screen_id, element_id, source, *, direction="source", ascii_only=False, theme="default", zoom="auto", width=None, height=None, arrow_style="filled", detail_provider=None)` | Draw a Mermaid diagram in a `canvas-diagram` element of an open workspace screen. Arrow keys, `h`, `j`, `k`, `l`, and `Tab` move the selection. `+` zooms in, `-` zooms out, and `r` resets the zoom. `Ctrl` with the mouse wheel zooms, and the plain wheel pans. Zoom never enters a detail level that exceeds `width` or `height` in cells. Set `width` or `height` to limit the diagram size. A diagram that does not fit at the smallest level raises `ValueError`. Pass an optional `detail_provider` to open child diagrams or structured inspector fields. Call it in the `ready` event of the screen. Raises `ValueError` with a `fix:` line when the screen, the element, or the source is invalid. In a sequence diagram, the arrow keys step through the events in order and the selected event is highlighted. |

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
| `create(*segments, payload=None)` | Create a breadcrumb state. Returns a `BreadcrumbState`. |
| `push(state, segment, payload=None)` | Append a segment to `state`. |
| `back(state)` | Move `state` to the previous segment. |
| `jump_to(state, index)` | Move `state` to the segment at `index`. |
| `payload_for(state, index)` | Read the payload of the segment at `index`. |
| `segments(state)` | Return the segment names of `state`. |

Every method except `create` takes the breadcrumb state as its first argument.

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
| `open_input_form_popup(schema, on_done, validator=None)` | Show a form popup. |
| `close_input_form_popup()` | Close the form popup. |
| `show_workspace_markdown_page(title, markdown, next_command="", previous_command="")` | Show a Markdown page. |
| `show_workspace_layout_page(title, layout, next_command="", previous_command="")` | Show a layout page. `layout` is a typed node from `brave_tui_sdk` (see [Layout nodes](#layout-nodes)). A plain dict is checked the same way. |
| `show_command_center()` | Show the command center. |
| `hide_command_center()` | Hide the command center. |
| `register_input_prefix(prefix, handler)` | Handle command center input that starts with a prefix. |
| `register_inline_prefix(prefix, handler)` | Handle a prefix inside the command center input. |
| `register_prefix_completer(prefix, completer)` | Complete a prefix. |
| `register_completion_provider(provider)` | Add a completion provider. |
| `set_command_center_text(text)` | Set the text in the command center. |
| `set_command_center_prefix(prefix)` | Set or clear the command center prefix. |
| `set_command_center_read_only(read_only)` | Make the command center read-only or editable. |
| `show_bottom_panel(title, text)` | Show text in the bottom panel. |
| `append_bottom_panel(header, body, footer="", *, footer_style="dim", preview_lines=None, notice="", accent="cyan")` | Add a block to the bottom panel. |
| `replace_last_bottom_panel(header, body, footer="", *, footer_style="dim", preview_lines=None, notice="", accent="cyan", header_style="", thinking="", tools="")` | Replace the newest transcript box, or append one when the panel is empty. |
| `hide_bottom_panel()` | Hide the bottom panel. |
| `start_live_terminal(session, *, on_exit)` | Show a live terminal session. `on_exit` runs when the session ends. |
| `style_contract()` | Return the TCSS rules as a dict. |
| `validate_stylesheet(extension_name, css_text)` | Return a list of problems in a stylesheet. |

`sdk.devtools` is documented on the [TUI devtools](tui-devtools.md) page.

## Markup Classes and Functions

| Symbol | Import path | Purpose |
|---|---|---|
| `parse_markup(markup, registry)` | `brave_tui_sdk` | Parse BSML text with a registry. Returns a list of `UINode` items and strings. |
| `MarkupParser(registry)` | `brave_tui_sdk` | The parser class behind `parse_markup`. |
| `MarkupError` | `brave_tui_sdk` | The error that the parser raises. |
| `UINode` | `brave_tui_sdk` | One element of a parsed document. |
| `BsmlSchemaValidator` | `brave_tui_sdk` | Checks a document against the schema. |
| `ComponentRegistry` | `brave_tui_sdk` | Maps tag names to component specs. |
| `ComponentSpec` | `brave_tui_sdk` | Describes one tag and the factory that builds its widget. |
| `create_default_registry()` | `brave_tui_sdk.app.builtin_components` | Returns the registry of the 91 built-in tags. |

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
| `SurfaceDescriptor(id, owner_extension, title, kind, lifetime, min_width=40, min_height=8, focusable=True)` | `brave_tui_sdk` | Describes a surface slot. |
| `LIFETIME_STEP`, `LIFETIME_WORKFLOW`, `LIFETIME_PERSISTENT`, `LIFETIME_OVERLAY`, `LIFETIME_MODAL` | `brave_tui_sdk` | Lifetime values for a surface. |
| `EventEnvelope.create(event_type, source_extension, payload=None, workflow_id=None, step_id=None, execution_id=None, schema_version=1)` | `brave_tui_sdk` | Build an event envelope. |
| `UIEvent(name, element_id, value=None)` | `brave_tui_sdk` | An event from a BSML element. See the [BSML syntax reference](../bsml/events.md#event-data). |
| `BreadcrumbState(*segments, payload=None)` | `brave_tui_sdk` | Tracks navigation segments and payloads. |

## Layout nodes

`show_workspace_layout_page` takes one node. Import the node classes from `brave_tui_sdk`. Each class sends the host format, a dict with a `type` key. A plain dict is accepted and checked the same way. An unknown type, a missing key, or a bad container direction raises `ValueError` with a `fix:` line.

| Class | Host `type` | Fields |
|---|---|---|
| `MarkdownNode(value)` | `markdown` | Markdown text. |
| `TextNode(value)` | `text` | Plain text. |
| `CodeNode(value, language="")` | `code` | A code block. |
| `PreviewNode(field)` | `preview` | The value of a named field. |
| `BsmlNode(value, event_handlers={})` | `bsml` | BSML markup. `event_handlers` maps an event name to a callable. |
| `ButtonNode(label, command, variant="")` | `button` | A button. The host runs `command` as a command-center command. |
| `ContainerNode(children, direction="vertical")` | `container` | Children in a `vertical` or `horizontal` layout. |
| `ScrollNode(child)` | `scroll` | A scrollable child. |
| `CollapsibleNode(title, child, collapsed=False)` | `collapsible` | A titled section that folds. |


#### Canvas detail provider

Import the provider protocol and immutable result from their component modules:

```python
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail import DiagramCanvasDetail
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail_provider import DiagramCanvasDetailProvider
```

Implement `resolve(context_id, item_id, label)` and return `DiagramCanvasDetail(context_id, title, source=...)` for a child diagram, or `DiagramCanvasDetail(context_id, title, fields=((key, value), ...))` for inspector details. Return `None` when the selected item has no registered detail. Keep context ids stable and use the semantic item ids supplied by the renderer.
