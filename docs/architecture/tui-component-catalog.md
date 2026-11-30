# TUI component catalog

This page lists the BSML component tags that the BRAVE TUI accepts.
For each tag, it gives the allowed attributes, the events that you can bind, and a BSML example.

Every example on this page passes the runtime validator.

Read [bsml.md](../bsml.md) for the markup rules.
Read [tui-sdk-reference.md](tui-sdk-reference.md) for the Python SDK.

## How to read this page

- **Tag** is the element name that you write in BSML.
- **Attributes** are the names that the component validator accepts on that tag.
- **Events** are the attributes that bind a handler. The value is the name of an extension command.
- **Payload** is the value that the host sends to the bound command.

## Rules for every component

1. Write an `id` on every element that has an event. Write `id` on every component root.
2. Write boolean attributes as `true` or `false`. Accepted literals are `true`, `false`, `1`, `0`, `yes`, `no`, `on`, `off`, and an empty value.
3. Remove every attribute that the component does not list. The validator rejects it with `unsupported <name> attributes: <names>`.
4. Bind only the events that the table in [Events](#events) lists for the tag. The validator rejects other event attributes.
5. Use unique `id` values. The parser rejects duplicate ids.

## Component index

| Component | Tags | Screen class | Import path |
| --- | --- | --- | --- |
| [Accordion](#accordion) | `accordion`, `accordion-item` | `AccordionComponentScreen` | `brave_tui_sdk.screen_components.accordion.accordion_screen` |
| [Alert](#alert) | `alert` | `AlertComponentScreen` | `brave_tui_sdk.screen_components.alert.alert_screen` |
| [Badge](#badge) | `badge` | `BadgeComponentScreen` | `brave_tui_sdk.screen_components.badge.badge_screen` |
| [Command palette](#command-palette) | `command-palette`, `command-option` | `CommandPaletteComponentScreen` | `brave_tui_sdk.screen_components.command_palette.command_palette_screen` |
| [Dialog](#dialog) | `dialog`, `modal` | `DialogComponentScreen` | `brave_tui_sdk.screen_components.dialog.dialog_screen` |
| [Dropdown](#dropdown) | `dropdown`, `dropdown-option` | `DropdownComponentScreen` | `brave_tui_sdk.screen_components.dropdown.dropdown_screen` |
| [Form](#form) | `form` | Runtime container | Not applicable |
| [Input controls](#input-controls) | `input`, `checkbox`, `switch`, `radio-group`, `radio`, `button`, `date-picker`, `time-picker`, `calendar-picker` | Runtime widgets | Not applicable |
| [List](#list) | `ul`, `ol`, `menu`, `li` | `ListComponentScreen` | `brave_tui_sdk.screen_components.list.list_screen` |
| [Log viewer](#log-viewer) | `log-viewer`, `line` | `LogViewerComponentScreen` | `brave_tui_sdk.screen_components.log_viewer.log_viewer_screen` |
| [Markdown](#markdown) | `markdown` | `MarkdownComponentScreen` | `brave_tui_sdk.screen_components.markdown.markdown_screen` |
| [Notification toast](#notification-toast) | `toast`, `notification` | `NotificationToastComponentScreen` | `brave_tui_sdk.screen_components.notification_toast.notification_toast_screen` |
| [Progress bar](#progress-bar) | `progress` | `ProgressBarComponentScreen` | `brave_tui_sdk.screen_components.progress_bar.progress_bar_screen` |
| [Sparkline](#sparkline) | `sparkline` | `SparklineComponentScreen` | `brave_tui_sdk.screen_components.sparkline.sparkline_screen` |
| [Spinner](#spinner) | `spinner` | `SpinnerComponentScreen` | `brave_tui_sdk.screen_components.spinner.spinner_screen` |
| [Status](#status) | `status` | `StatusComponentScreen` | `brave_tui_sdk.screen_components.status.status_screen` |
| [Table](#table) | `table`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` | `TableComponentScreen` | `brave_tui_sdk.screen_components.table.table_screen` |
| [Data grid](#data-grid) | `data-grid`, `row`, `cell` | Runtime widget | Not applicable |
| [Tabs](#tabs) | `tabs`, `tab` | `TabsComponentScreen` | `brave_tui_sdk.screen_components.tabs.tabs_screen` |
| [Text box](#text-box) | `textarea` | `TextBoxComponentScreen` | `brave_tui_sdk.screen_components.text_box.text_box_screen` |
| [Tree view](#tree-view) | `tree-view`, `tree-item` | `TreeViewComponentScreen` | `brave_tui_sdk.screen_components.tree_view.tree_view_screen` |

The text and layout tags (`div`, `p`, `h1` to `h6`, `code`, `a`, `link`, `hr`, `details`, and `summary`) are described in [bsml.md](../bsml.md).

## Events

Event attributes start with `on`. The parser accepts these attribute names on elements that have an `id`:

`onclick`, `ondblclick`, `oninput`, `onchange`, `onfocus`, `onkeydown`, `onkeyup`, `onsubmit`, `onreset`, `oninvalid`, `onmouseover`, `onmouseout`, `onmouseenter`, `onmouseleave`, `onload`, `onscroll`, `on-row-select`, and `on-sort`.

`on-row-select` and `on-sort` work only on `table`.
An element that binds an event must have an `id`.

| Tag | Accepted event attributes | Payload sent to the bound command |
| --- | --- | --- |
| `button` | `onclick`, `onkeydown`, `onkeyup` | No payload for `onclick`. Key events send the key details. |
| `input`, `textarea`*, `date-picker`, `time-picker` | `oninput`, `onchange` | The current text as a string. Both attributes receive the same value. |
| `checkbox`, `switch`, `radio-group` | `onchange` | `true` or `false` for checkbox and switch. The selected radio `value` for radio group. |
| `calendar-picker` | `onchange` | No payload is defined in this release. |
| `dropdown`* | none | Not bindable. |
| `list`: `ul`, `ol`, `menu` | `onchange` | The selected `li` `value`. |
| `tree-view` | `onchange` | The selected `tree-item` `label`. |
| `command-palette` | `onchange` | The selected `command-option` `value`. |
| `tabs` | `onchange` | JSON: `{"tab_id", "label"}`. |
| `table` | `on-row-select`, `on-sort` | JSON: `{"row_id"}` for row select. JSON: `{"column_key", "reverse"}` for sort. |
| `data-grid` | `onchange` | JSON: `{"row_id", "column_key", "value"}` after a cell edit. |
| `form` | `onsubmit`, `onreset`, `oninvalid` | Submit sends the JSON object of field values. Invalid sends `{"errors", "values"}`. Reset has no payload. |
| `accordion` | none | Not bindable. |
| `alert`, `badge`, `dialog`, `markdown`, `progress`, `sparkline`, `spinner`, `status`, `toast`, `log-viewer` | none | Not bindable. |

`*` The validator rejects every event attribute on `textarea` and `dropdown`.
Do not bind an event to these tags.

Generic elements such as `div` and `p` accept `onclick`. Give them an `id`.

## Accordion

- **Tags:** `accordion` (root), `accordion-item` (child).
- **Root attributes:** `id`.
- **Item attributes:** `title`, `collapsed`.
- **Events:** none. The validator rejects every event attribute on `accordion`.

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
- **Attributes:** `id`, `text`, `severity`.
- **Severity values:** `info` (default), `success`, `warning`, `warn` (same as `warning`), `error`. The alert shows a framed block in the severity colour. Other values fail with `<alert> severity 'x' is invalid. Use one of: ...`.
- **Events:** none.

```xml
<alert id="save-result" severity="success" text="Profile saved." />
```

## Badge

- **Tag:** `badge`. It is a void element.
- **Attributes:** `id`, `text`.
- **Events:** none.

```xml
<badge id="unread" text="3 new" />
```

## Command palette

- **Tags:** `command-palette` (root), `command-option` (child, void).
- **Root attributes:** `id`, `onchange`.
- **Option attributes:** `label`, `value`.
- **Payload:** The `value` of the selected `command-option`.

```xml
<command-palette id="commands" onchange="run_command">
  <command-option label="Show status" value="/status" />
  <command-option label="Show help" value="/help" />
</command-palette>
```

## Dialog

- **Tags:** `dialog`, `modal`. Both tags use the same validator.
- **Attributes:** `id`, `title`.
- **Events:** none documented for BSML.

```xml
<dialog id="confirm" title="Confirm">
  <p>Delete this item?</p>
</dialog>
```

## Dropdown

- **Tags:** `dropdown` (root), `dropdown-option` (child, void).
- **Root attributes:** `id`, `name`, `prompt`, `value`, `allow-blank`, `disabled`, `required`, `readonly`.
- **Option attributes:** `value`, `label`.
- **Boolean attributes:** `allow-blank`, `disabled`, `required`, `readonly`. The validator checks these.
- **Events:** none. The validator rejects `onchange` and `oninput`.

```xml
<dropdown id="environment" name="environment" prompt="Choose an environment">
  <dropdown-option value="dev" label="Development" />
  <dropdown-option value="prod" label="Production" />
</dropdown>
```

## Form

- **Tag:** `form`.
- **Attributes:** `id`, `onsubmit`, `onreset`, `oninvalid`.
- **Submit payload:** A JSON object. Its keys are the `name` values of the controls. Its values are the current control values.
- **Invalid payload:** A JSON object with `errors` and `values`.
- **Reset payload:** None. The form resets every control to its initial value.

```xml
<form id="profile" onsubmit="save_profile" oninvalid="show_errors">
  <label for="display-name">Display name</label>
  <input id="display-name" name="display_name" required="true" placeholder="Name" />
  <button id="save" type="submit">Save</button>
</form>
```

## Input controls

- **Tags:** `input`, `checkbox`, `switch`, `radio-group` (with `radio` children), `button`, `date-picker`, `time-picker`, `calendar-picker`.
- **Radio label:** The text inside a `radio` element is its label. The `radio` attributes are `value`, `checked`, `disabled`, `name`, and `required`.
- **Events:**
  - `input` accepts `oninput` and `onchange`. Both attributes receive the text as a string.
  - `checkbox` and `switch` accept `onchange`. The payload is `true` or `false`.
  - `radio-group` accepts `onchange`. The payload is the `value` of the selected `radio`.
  - `button` accepts `onclick`, `onkeydown`, and `onkeyup`. A button with `type="submit"` submits its enclosing `form`.
  - `date-picker` and `time-picker` are `Input` subclasses. They accept `oninput` and `onchange`, and send the text value as a string.
  - `calendar-picker` accepts `onchange`. No payload is defined in this release.
- **Calendar month:** `calendar-picker` `month` uses the `YYYY-MM` format. Any other format fails with `calendar-picker month must use YYYY-MM format.`

```xml
<input id="search" name="search" type="text" placeholder="Search" oninput="filter_items" />
<checkbox id="notify" name="notify" checked="true" onchange="set_notify" />
<switch id="dark-mode" name="dark_mode" onchange="set_theme" />
<radio-group id="size" name="size" onchange="set_size">
  <radio value="small">Small</radio>
  <radio value="large">Large</radio>
</radio-group>
<button id="go" type="button" onclick="run_report">Run report</button>
<date-picker id="start" name="start" value="2026-01-31" />
<time-picker id="start-time" name="start_time" value="09:30" />
<calendar-picker id="calendar" name="calendar" month="2026-01" />
```

## List

- **Tags:** `ul`, `ol`, `menu` (containers), and `li` (item).
- **Container attributes:** `id`, `onchange`.
- **Item attributes:** `value`.
- **Payload:** The `value` of the selected `li`.

```xml
<ul id="services" onchange="open_service">
  <li value="billing">Billing</li>
  <li value="support">Support</li>
</ul>
```

## Log viewer

- **Tags:** `log-viewer` (root), `line` (child).
- **Attributes:** `id`, `highlight`, `auto-scroll`.
- **Events:** none.

```xml
<log-viewer id="build-log" highlight="true" auto-scroll="true">
  <line>Build started.</line>
  <line>Build finished.</line>
</log-viewer>
```

## Markdown

- **Tag:** `markdown`. It is a void element.
- **Attributes:** `id`, `text`.
- **Events:** none.

```xml
<markdown id="notes" text="**Ready** for review." />
```

## Notification toast

- **Tags:** `toast`, `notification`. Both tags use the same validator and render as an alert block.
- **Attributes:** `id`, `text`, `severity`.
- **Severity values:** `info` (default), `success`, `warning`, `warn` (same as `warning`), `error`.
- **Events:** none.

```xml
<toast id="saved" severity="info" text="Changes saved." />
```

## Progress bar

- **Tag:** `progress`. It is a void element.
- **Attributes:** `id`, `total`, `value`, `show-percentage`, `show-eta`.
- **Numeric attributes:** `total` and `value` must be numeric. Other values fail with `progress_bar attribute 'X' must be numeric`.
- **Boolean attributes:** `show-percentage` and `show-eta`.
- **Events:** none.

```xml
<progress id="import" total="10" value="4" show-percentage="true" />
```

## Sparkline

- **Tag:** `sparkline`. It is a void element.
- **Attributes:** `id`, `data`.
- **Data format:** A comma-separated list of numbers. Other values fail with `sparkline attribute 'data' must contain numeric values`.
- **Events:** none.

```xml
<sparkline id="latency" data="12,18,9,22,15" />
```

## Spinner

- **Tag:** `spinner`. It is a void element.
- **Attributes:** `id`.
- **Events:** none.

```xml
<spinner id="loading" />
```

## Status

- **Tag:** `status`. It is a void element.
- **Attributes:** `id`, `text`.
- **Events:** none.

```xml
<status id="connection" text="Connected" />
```

## Table

- **Tags:** `table` (root), `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td`.
- **Root attributes:** `id`, `name`, `on-row-select`, `on-sort`, `disabled`, `border`.
- **Boolean attributes:** `disabled`. Other values fail with `table attribute 'disabled' must be true or false`.
- **Events:**
  - `on-row-select` sends `{"row_id"}`.
  - `on-sort` sends `{"column_key", "reverse"}`.
- Column attributes are listed in `builtin_components.py`.

```xml
<table id="services" on-row-select="open_service" on-sort="sort_services">
  <thead>
    <tr>
      <th>Name</th>
      <th>Status</th>
    </tr>
  </thead>
  <tbody>
    <tr id="billing">
      <td>Billing</td>
      <td>Running</td>
    </tr>
  </tbody>
</table>
```

## Data grid

- **Tags:** `data-grid` (root), `row` (child), `cell` (child).
- **Root attributes:** `id`, `name`, `onchange`.
- **Cell attributes:** `column`.
- **Payload:** After a cell edit, the grid sends JSON with `row_id`, `column_key`, and `value`. A failed commit sends the same keys plus `reason`.

```xml
<data-grid id="inventory" name="inventory" onchange="save_cell">
  <row>
    <cell column="sku">A-100</cell>
    <cell column="qty">4</cell>
  </row>
</data-grid>
```

## Tabs

- **Tags:** `tabs` (root), `tab` (child).
- **Root attributes:** `id`, `name`, `disabled`, `onchange`.
- **Tab attributes:** `label`.
- **Payload:** JSON with `tab_id` and `label` of the active tab.

```xml
<tabs id="views" onchange="switch_view">
  <tab label="Summary">
    <p>Summary content</p>
  </tab>
  <tab label="Details">
    <p>Details content</p>
  </tab>
</tabs>
```

## Text box

- **Tag:** `textarea`.
- **Attributes:** `id`, `name`, `value`, `disabled`, `required`, `readonly`.
- **Boolean attributes:** `disabled`, `required`, `readonly`.
- **Events:** none. The validator rejects every event attribute on `textarea`.

```xml
<textarea id="description" name="description" value="Draft text" required="true" />
```

## Tree view

- **Tags:** `tree-view` (root), `tree-item` (child).
- **Root attributes:** `id`, `label`, `onchange`.
- **Item attributes:** `label`.
- **Payload:** The `label` of the selected `tree-item`.

```xml
<tree-view id="folders" label="Root" onchange="open_folder">
  <tree-item label="Reports" />
  <tree-item label="Archive" />
</tree-view>
```

## Validation error reference

| Error text | Cause |
| --- | --- |
| `unsupported <name> attributes: <names>` | The tag does not list the attribute. Remove it. |
| `Unsupported element <tag>.` | The tag does not exist in the BSML registry. |
| `Unsupported attribute 'x' on <tag>.` | The parser does not accept the attribute on the tag. |
| `Duplicate attribute` | The same attribute appears twice on one tag. |
| `The <event> attribute is supported only on <table>.` | `on-row-select` or `on-sort` appears on another tag. |
| `Elements with events must have an id.` | An element binds an event but has no `id`. |
| `<alert> severity 'x' is invalid. Use one of: ...` | The severity value is not in the list. Use `info`, `success`, `warning`, `warn`, or `error`. |
| `<tag> attribute 'X' must be true or false` | A boolean attribute holds another value. |
| `progress_bar attribute 'X' must be numeric` | A numeric attribute holds text. |
| `sparkline attribute 'data' must contain numeric values` | The `data` list holds a non-numeric value. |
