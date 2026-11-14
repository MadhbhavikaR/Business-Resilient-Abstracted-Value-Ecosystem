# TUI component catalog

This page lists each component screen in the BRAVE TUI SDK.
For each component, it gives the tags, the allowed attributes, the events, and a BSML example.

## How to read this page

- **Tag** is the BSML element name that you write in markup.
- **Import path** is the Python module that holds the component screen class.
- **Attributes** are the values that the component validator accepts.
- **Events** are the bindings that you can set on a tag. An event attribute such as `onchange` runs an extension command with a payload.
- **Examples** pass the runtime validator. Each example uses only verified tags and attributes.

Read [bsml.md](../bsml.md) for the markup rules.
Read [tui-sdk-reference.md](tui-sdk-reference.md) for the Python SDK.

## Rules that apply to every component

1. Write an `id` on every component root. Event payloads and runtime lookups use the `id`.
2. Use boolean attributes as `"true"` or `"false"`. The validator rejects other values for boolean attributes.
3. Do not add attributes that the component does not list. The validator rejects them with `unsupported <name> attributes: <names>`.
4. Do not bind an event attribute that the validator does not allow. Read the [Events](#event-summary) table.

## Import path pattern

Each component folder uses this pattern:

```text
brave_tui_sdk.screen_components.<folder>.<folder>_screen
```

Each folder also contains a `*_controller.py`, a `*_model.py`, a `*_service.py`, a `.bsml` template, and a `.tcss` style file.
The `*_cli.py` file declares a CLI command name. See [CLI names](#cli-names).

## Component index

| Component | Tags | Screen class | Import path |
| --- | --- | --- | --- |
| [accordion](#accordion) | `accordion`, `accordion-item` | `AccordionComponentScreen` | `brave_tui_sdk.screen_components.accordion.accordion_screen` |
| [alert](#alert) | `alert` | `AlertComponentScreen` | `brave_tui_sdk.screen_components.alert.alert_screen` |
| [badge](#badge) | `badge` | `BadgeComponentScreen` | `brave_tui_sdk.screen_components.badge.badge_screen` |
| [breadcrumb](#breadcrumb) | `ul`, `li` | `BreadcrumpComponentScreen` | `brave_tui_sdk.screen_components.breadcrump.breadcrump_component_screen` |
| [command-palette](#command-palette) | `command-palette`, `command-option` | `CommandPaletteComponentScreen` | `brave_tui_sdk.screen_components.command_palette.command_palette_screen` |
| [dialog](#dialog) | `dialog`, `modal` | `DialogComponentScreen` | `brave_tui_sdk.screen_components.dialog.dialog_screen` |
| [dropdown](#dropdown) | `dropdown`, `dropdown-option` | `DropdownComponentScreen` | `brave_tui_sdk.screen_components.dropdown.dropdown_screen` |
| [form field](#form-field) | `form`, `label`, `input` | `FormFieldComponentScreen` | `brave_tui_sdk.screen_components.form_field.form_field_screen` |
| [list](#list) | `ul`, `ol`, `menu`, `li` | `ListComponentScreen` | `brave_tui_sdk.screen_components.list.list_screen` |
| [log viewer](#log-viewer) | `log-viewer`, `line` | `LogViewerComponentScreen` | `brave_tui_sdk.screen_components.log_viewer.log_viewer_screen` |
| [markdown](#markdown) | `markdown` | `MarkdownComponentScreen` | `brave_tui_sdk.screen_components.markdown.markdown_screen` |
| [notification toast](#notification-toast) | `toast`, `notification` | `NotificationToastComponentScreen` | `brave_tui_sdk.screen_components.notification_toast.notification_toast_screen` |
| [progress bar](#progress-bar) | `progress` | `ProgressBarComponentScreen` | `brave_tui_sdk.screen_components.progress_bar.progress_bar_screen` |
| [sparkline](#sparkline) | `sparkline` | `SparklineComponentScreen` | `brave_tui_sdk.screen_components.sparkline.sparkline_screen` |
| [spinner](#spinner) | `spinner` | `SpinnerComponentScreen` | `brave_tui_sdk.screen_components.spinner.spinner_screen` |
| [status](#status) | `status` | `StatusComponentScreen` | `brave_tui_sdk.screen_components.status.status_screen` |
| [table](#table) | `table`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` | `TableComponentScreen` | `brave_tui_sdk.screen_components.table.table_screen` |
| [tabs](#tabs) | `tabs`, `tab` | `TabsComponentScreen` | `brave_tui_sdk.screen_components.tabs.tabs_screen` |
| [text box](#text-box) | `textarea` | `TextBoxComponentScreen` | `brave_tui_sdk.screen_components.text_box.text_box_screen` |
| [tree view](#tree-view) | `tree-view`, `tree-item` | `TreeViewComponentScreen` | `brave_tui_sdk.screen_components.tree_view.tree_view_screen` |

Each folder also has a controller class.
The controller class name follows the pattern `<Name>ComponentController`.
The breadcrumb controller is `BreadcrumbComponentController`.

## Event summary

| Component | Event attribute that the validator accepts | Payload that the host sends |
| --- | --- | --- |
| accordion | none | Not bindable. The host sends `{"item_id", "title"}` JSON when the user changes an item. |
| breadcrumb (`ul`) | `onchange` | The selected `value`. |
| command-palette | `onchange` | The selected command `value`. |
| dropdown | none | Not bindable. The host sends the selected value, or an empty string for a blank selection. |
| form (`form`) | `onsubmit`, `onreset`, `oninvalid` | See [Form events](#form-field). |
| list (`ul`, `ol`, `menu`) | `onchange` | The selected `li` `value`. |
| table | `on-row-select`, `on-sort` | `{"row_id"}` JSON, and `{"column_key", "reverse"}` JSON. |
| tabs | `onchange` | `{"tab_id", "label"}` JSON. |
| text box (`textarea`) | none | Not bindable. The host sends the text when the user edits it. |
| tree view | `onchange` | The selected item `label`. |
| input, checkbox, switch, radio group, button | `oninput`, `onchange`, `onclick` (see [bsml.md](../bsml.md)) | The value as a string. |

When the value changes, the host sends the same value to both `oninput` and `onchange` bindings on the element.
Bind `onchange` for value changes. Not verified on a live host for the order of the two calls.

## Accordion

- **Tags:** `accordion` (root), `accordion-item` (child).
- **Import path:** `brave_tui_sdk.screen_components.accordion.accordion_screen`.
- **Root attributes:** `id`.
- **Item attributes:** `title`, `collapsed` (boolean).
- **Events:** The validator rejects `onchange` on `accordion`. You cannot bind an event to an accordion from BSML. The host code sends `{"item_id", "title"}` JSON on item change. Not verified on a live host.
- **CLI name (declared):** `tui component accordion`.

Example:

```xml
<accordion id="faq">
  <accordion-item title="Section one" collapsed="false">
    <p>Primary content</p>
  </accordion-item>
  <accordion-item title="Section two" collapsed="true">
    <p>Secondary content</p>
  </accordion-item>
</accordion>
```

## Alert

- **Tag:** `alert`. It is a void element.
- **Import path:** `brave_tui_sdk.screen_components.alert.alert_screen`.
- **Attributes:** `id`, `text`, `severity`.
- **Severity values:** `info`, `success`, `warning`, `warn`, `error`. Other values fail with `alert severity must be info, success, warning/warn, or error`.
- **Events:** none.
- **CLI name (declared):** `tui component alert`.

Example:

```xml
<alert id="save-result" severity="success" text="Profile saved." />
```

## Badge

- **Tag:** `badge`. It is a void element.
- **Import path:** `brave_tui_sdk.screen_components.badge.badge_screen`.
- **Attributes:** `id`, `text`.
- **Events:** none.
- **CLI name (declared):** `tui component badge`.

Example:

```xml
<badge id="unread-count" text="3 new" />
```

## Breadcrumb

- **Tags:** `ul` (root) with `li` children. The folder name is `breadcrump`.
- **Import path:** `brave_tui_sdk.screen_components.breadcrump.breadcrump_component_screen`.
  The module `brave_tui_sdk.screen_components.breadcrump.breadcrump_screen` defines a separate class named `Breadcrumb`.
- **Root attributes:** `id`, `onchange`.
- **Item attributes:** `value`.
- **Events:** `onchange` on the root `ul`. The payload is the selected `li` `value`. Not verified on a live host.
- **CLI name (declared):** `tui component breadcrumb`.

Example:

```xml
<ul id="breadcrumb" onchange="open_breadcrumb">
  <li value="home">Home</li>
  <li value="workspace">Workspace</li>
  <li value="current">Current</li>
</ul>
```

## Command palette

- **Tags:** `command-palette` (root), `command-option` (child).
- **Import path:** `brave_tui_sdk.screen_components.command_palette.command_palette_screen`.
- **Root attributes:** `id`, `onchange`.
- **Option attributes:** `value`, `label`.
- **Events:** `onchange`. The payload is the selected option `value`. Not verified on a live host.
- **CLI name (declared):** `tui component command-palette`.

Example:

```xml
<command-palette id="palette" onchange="run_palette_command">
  <command-option label="Status" value="/status" />
  <command-option label="Help" value="/help" />
</command-palette>
```

## Dialog

- **Tags:** `dialog`, and the alias `modal`. Both map to the same component.
- **Import path:** `brave_tui_sdk.screen_components.dialog.dialog_screen`.
- **Attributes:** `id`, `title`.
- **Events:** none.
- **CLI name (declared):** `tui component dialog`.

Example:

```xml
<dialog id="confirm-dialog" title="Confirm">
  <p>Do you want to continue?</p>
  <button id="confirm-yes" onclick="confirm_yes">Yes</button>
</dialog>
```

## Dropdown

- **Tags:** `dropdown` (root), `dropdown-option` (child).
- **Import path:** `brave_tui_sdk.screen_components.dropdown.dropdown_screen`.
- **Root attributes:** `id`, `name`, `prompt`, `value`, `required` (boolean), `readonly` (boolean), `disabled` (boolean), `allow-blank` (boolean).
- **Option attributes:** `value`, `label`, `selected` (boolean), `disabled` (boolean). The option text is the label.
- **Events:** The validator rejects `onchange` on `dropdown`. The host code sends the selected value, or an empty string for a blank selection, to change bindings. You cannot bind the event from BSML. Not verified on a live host.
- **CLI name (declared):** `tui component dropdown`.

Example:

```xml
<dropdown id="environment" name="environment" prompt="Select environment">
  <dropdown-option value="dev" selected="true">Development</dropdown-option>
  <dropdown-option value="prod">Production</dropdown-option>
</dropdown>
```

## Form field

- **Tags:** `form` (root), with `label` and `input` children. The shipped template uses these tags.
- **Import path:** `brave_tui_sdk.screen_components.form_field.form_field_screen`.
- **Root attributes:** `id`, `onsubmit`, `onreset`, `oninvalid`.
  The runtime parser rejects `name` on the `form` tag: `Unsupported attribute 'name' on <form>.`
  Do not write `name` on `form`. Use `name` on `input` children.
- **Input attributes:** `id`, `name`, `type`, `value`, `placeholder`, `password`, `disabled`, `required`, `readonly`, `checked`, `minlength`, `maxlength`, `pattern`, `size`.
- **Events:**
  - `onsubmit`: the host sends the field values as JSON.
  - `oninvalid`: the host sends `{"errors", "values"}` JSON.
  - `onreset`: the host sends no value.
- **CLI name (declared):** `tui component form_field`.

Example:

```xml
<form id="profile-form" onsubmit="save_profile" oninvalid="show_profile_errors">
  <label for="display-name">Display name</label>
  <input id="display-name" name="display-name" type="text" placeholder="Enter name" required="true" />
</form>
```

## List

- **Tags:** `ul`, `ol`, or `menu` (root), with `li` children. The validator accepts `onchange` on `ul`, `ol`, and `menu`.
- **Import path:** `brave_tui_sdk.screen_components.list.list_screen`.
- **Root attributes:** `id`, `onchange`.
- **Item attributes:** `value`.
- **Events:** `onchange`. The payload is the selected `li` `value`. Not verified on a live host.
- **CLI name (declared):** `tui component list`.

Example:

```xml
<ul id="item-list" onchange="open_item">
  <li value="item-1">Item 1</li>
  <li value="item-2">Item 2</li>
</ul>
```

## Log viewer

- **Tags:** `log-viewer` (root), `line` (child).
- **Import path:** `brave_tui_sdk.screen_components.log_viewer.log_viewer_screen`.
- **Attributes:** `id`, `highlight` (boolean), `auto-scroll` (`"true"` or `"false"`).
- **Events:** none.
- **CLI name (declared):** `tui component log-viewer`.

The validator requires `highlight` to be a boolean. `highlight="ERROR"` fails with `<log-viewer> attribute 'highlight' must be one of: , 0, 1, false, no, off, on, true, yes.`

Example:

```xml
<log-viewer id="build-log" highlight="true" auto-scroll="true">
  <line>Build started</line>
  <line>Build finished</line>
</log-viewer>
```

## Markdown

- **Tag:** `markdown`.
- **Import path:** `brave_tui_sdk.screen_components.markdown.markdown_screen`.
- **Attributes:** `id`, `text`. The shipped template uses the element body for the markdown text.
- **Events:** none.
- **CLI name (declared):** `tui component markdown`.

Example:

```xml
<markdown id="help-text">
  # Help

  - Use **markdown** for formatted text.
  - Keep each line short.
</markdown>
```

## Notification toast

- **Tags:** `toast` and `notification`. Both map to the same component.
- **Import path:** `brave_tui_sdk.screen_components.notification_toast.notification_toast_screen`.
- **Attributes:** `id`, `text`, `severity`.
- **Severity values:** `info`, `success`, `warning`, `warn`, `error`.
- **Events:** none.
- **CLI name (declared):** `tui component notification_toast`.

Example:

```xml
<toast id="sync-toast" text="Sync complete" severity="info" />
```

## Progress bar

- **Tag:** `progress`.
- **Import path:** `brave_tui_sdk.screen_components.progress_bar.progress_bar_screen`.
- **Attributes:** `id`, `total` (number), `value` (number), `show-percentage` (boolean), `show-eta` (boolean).
- **Events:** none.
- **CLI name (declared):** `tui component progress_bar`.

The validator requires `total` and `value` to be numeric. `value="abc"` fails with `value must be numeric.`

Example:

```xml
<progress id="download" total="100" value="35" show-percentage="true" />
```

## Sparkline

- **Tag:** `sparkline`.
- **Import path:** `brave_tui_sdk.screen_components.sparkline.sparkline_screen`.
- **Attributes:** `id`, `data`. `data` is a comma-separated list of numbers. A list in square brackets, such as `[1,2,3]`, is also accepted.
- **Events:** none.
- **CLI name (declared):** `tui component sparkline`.

Example:

```xml
<sparkline id="cpu-trend" data="1,2,3,4,3,2,5" />
```

## Spinner

- **Tag:** `spinner`. It is a void element.
- **Import path:** `brave_tui_sdk.screen_components.spinner.spinner_screen`.
- **Attributes:** `id`.
- **Events:** none.
- **CLI name (declared):** `tui component spinner`.

Example:

```xml
<spinner id="loading" />
```

## Status

- **Tag:** `status`. It is a void element.
- **Import path:** `brave_tui_sdk.screen_components.status.status_screen`.
- **Attributes:** `id`, `text`.
- **Events:** none.
- **CLI name (declared):** `tui component status`.

Example:

```xml
<status id="connection" text="ready" />
```

## Table

- **Tags:**
  - `table` (root, with `name`, `border`, `disabled`, `on-row-select`, `on-sort`).
  - `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`.
  - `th` (header cell, with `key`).
  - `td` (body cell, with `column`).
- **Import path:** `brave_tui_sdk.screen_components.table.table_screen`.
- **Root attributes:** `id`, `name`, `border` (boolean), `disabled` (boolean), `on-row-select`, `on-sort`.
- **Column attributes on `col`:** `span`, `key`, `label`, `format` (`text`, `int`, `float`, `bool`, `json`), `sortable`.
- **Events:**
  - `on-row-select`: the host sends `{"row_id"}` JSON for the selected row.
  - `on-sort`: the host sends `{"column_key", "reverse"}` JSON when the user sorts.
- **CLI name (declared):** `tui component table`.

Example:

```xml
<table id="hosts" name="hosts" on-row-select="select_host" on-sort="sort_hosts">
  <caption>Hosts</caption>
  <thead>
    <tr>
      <th key="name">Name</th>
      <th key="status">Status</th>
    </tr>
  </thead>
  <tbody>
    <tr id="host-1">
      <td column="name">alpha</td>
      <td column="status">ready</td>
    </tr>
  </tbody>
</table>
```

## Tabs

- **Tags:** `tabs` (root), `tab` (child).
- **Import path:** `brave_tui_sdk.screen_components.tabs.tabs_screen`.
- **Root attributes:** `id`, `name`, `disabled` (boolean), `onchange`.
- **Tab attributes:** `id`, `label`.
- **Events:** `onchange`. The payload is `{"tab_id", "label"}` JSON. Not verified on a live host.
- **CLI name (declared):** `tui component tabs`.

Example:

```xml
<tabs id="main-tabs" name="main-tabs" onchange="tab_changed">
  <tab id="tab-overview" label="Overview">
    <p>Overview content</p>
  </tab>
  <tab id="tab-details" label="Details">
    <p>Details content</p>
  </tab>
</tabs>
```

## Text box

- **Tag:** `textarea`.
- **Import path:** `brave_tui_sdk.screen_components.text_box.text_box_screen`.
- **Attributes:** `id`, `name`, `value`, `disabled` (boolean), `required` (boolean), `readonly` (boolean). The element body sets the initial text.
- **Events:** The validator rejects `onchange` on `textarea`. You cannot bind an event to a text box from BSML. Not verified on a live host.
- **CLI name (declared):** `tui component text_box`.

Example:

```xml
<textarea id="notes" name="notes" required="true">Enter text here</textarea>
```

## Tree view

- **Tags:** `tree-view` (root), `tree-item` (child).
- **Import path:** `brave_tui_sdk.screen_components.tree_view.tree_view_screen`.
- **Root attributes:** `id`, `label`, `onchange`.
- **Item attributes:** `label`.
- **Events:** `onchange`. The payload is the selected item `label` as a string. Not verified on a live host.
- **CLI name (declared):** `tui component tree-view`.

Example:

```xml
<tree-view id="file-tree" label="Root" onchange="open_node">
  <tree-item label="Branch A">
    <tree-item label="Leaf A1" />
  </tree-item>
</tree-view>
```

## CLI names

Each `*_cli.py` file declares one command name in a `COMMANDS` tuple. These names follow this pattern:

```text
tui component <name>
```

The names are not uniform.
The breadcrumb folder is `breadcrump`, and its command is `tui component breadcrumb`.
The text box folder is `text_box`, and its command is `tui component text_box`.
The log viewer command is `tui component log-viewer`, with a hyphen.

The `COMMANDS` tuples are not read by any code in `src/` or `extensions/` at the time of writing.
Do not rely on these commands until a human confirms that the CLI registers them.
Not verified on a live host.

## Verification

- Each example above passes the runtime validator. The shipped `.bsml` template of each folder also passes.
- Event payloads come from the render mixin code. They were not checked on a live host.
- The validator rejects `onchange` on `accordion`, `dropdown`, and `textarea`. These events cannot be bound from BSML.
