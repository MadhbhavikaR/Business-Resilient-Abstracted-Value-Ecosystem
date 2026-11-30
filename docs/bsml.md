# BSML Syntax Reference

BSML is the markup language for BRAVE terminal screens. You write BSML to describe what a screen shows. The TUI runtime parses the markup and builds the widgets.

This page covers the runtime markup. It lists the tags and attributes, the nesting rules, escaping, event attributes, and the errors that the parser and validator raise.

## Binding Layers

BRAVE uses three binding layers. Each layer uses its own placeholder syntax.

| Layer | Where it applies | Placeholder syntax |
|---|---|---|
| Runtime markup | Screens and components parsed by `brave_tui_sdk` | None. The markup is static. |
| Template files | `BsmlTemplateEngine` in `brave_tui_sdk` | `{{ name }}`, `{{ a.b }}`, `<if when="...">`, `<for each="...">` |
| Workspace screen | `open_workspace_screen` in the TUI runtime | `${key}` |

Write `{{ name }}` in template files.
Write `${key}` only in the markup that `open_workspace_screen` reads. The host fills each `${key}` from the `model` argument. Values are XML-escaped.

## Document Rules

1. Write each attribute once for each element.
2. Close every element, except a void element.
3. Use only the tags and attributes that the registry and the validator accept.
4. Give every element with an event attribute an `id`.

The parser uses the Python `HTMLParser` with HTML syntax. It accepts only the tags and attributes listed in this page.

## Escaping

Use standard HTML entities for special characters.

| To write | Use |
|---|---|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |
| `"` inside a double-quoted value | `&quot;` |

The parser decodes entities in text and in attribute values.

## Void Elements

A void element has no closing tag. The built-in void elements are:

- `br`, `calendar-picker`, `col`, `date-picker`, `hr`, `input`, `link`, `progress`, `sparkline`, `spinner`, `switch`, `time-picker`

Write a void element without a closing tag:

```html
<progress id="upload" total="10" value="3">
```

Do not write `<br></br>`. The parser rejects it with `Void element <br> must not have a closing tag.`

## Nesting Rules

Some tags accept only specific parents.

| Child tag | Required parent |
|---|---|
| `dropdown-option` | `dropdown` |
| `li` | `ul`, `ol`, or `menu` |
| `radio` | `radio-group` |
| `tab` | `tabs` |
| `tree-item` | `tree-view` or another `tree-item` |

The parser accepts a child in the wrong place. The validator raises an error for it, for example `<li> must be a direct child of one of: menu, ol, ul`. Run the validator for a complete check.

## Common Attributes

The parser accepts these attributes on every tag.

| Attribute | Purpose |
|---|---|
| `id` | Identifies the element. Events need an `id`. |
| `class` | Sets the CSS class for the TCSS stylesheet. |
| `hidden` | Hides the element when the value is true. |
| `title`, `tooltip`, `help`, `suggestion`, `warning`, `error` | Accepted text attributes. |
| `data-*` | Any attribute name that starts with `data-`. |
| Event attributes | See [Event Attributes](#event-attributes). |

## Event Attributes

An event attribute names a handler. The attribute value is the event name. The host calls the handler for that name.

| Attribute | Fires when |
|---|---|
| `onclick` | The element is clicked or a button is pressed. |
| `ondblclick` | The element is double-clicked. |
| `oninput` | The text of an input changes. |
| `onchange` | The value of a control changes. |
| `onfocus` | The element gets focus. |
| `onkeydown`, `onkeyup` | A key is pressed or released on the element. |
| `onsubmit`, `onreset`, `oninvalid` | A form action or a validation failure occurs. |
| `onmouseover`, `onmouseout`, `onmouseenter`, `onmouseleave` | The mouse moves over or away from the element. |
| `onload`, `onscroll` | The element loads or scrolls. |
| `on-row-select`, `on-sort` | A table row is selected or a column is sorted. Only `table` accepts these two attributes. |

An event attribute requires an `id` on the same element. The validator rejects an event attribute without an `id`.

### What the host receives

The host passes each event to a handler as a `UIEvent`. A `UIEvent` has three fields:

| Field | Type | Meaning |
|---|---|---|
| `name` | string | The event name from the attribute value. |
| `element_id` | string or none | The `id` of the element. |
| `value` | string or none | The value of the element. |

For a table row selection, `value` is JSON with the field `row_id`.
For a tab change, `value` is JSON with the fields `tab_id` and `label`.

If no handler is registered for `name`, the host calls `handle_event` with the same `UIEvent`.

## Boolean Values

The validator accepts these values for a boolean attribute:

`""`, `0`, `1`, `true`, `false`, `yes`, `no`, `on`, `off`

Any other value raises an error. Example error text for `<checkbox id="c" disabled="maybe">`:

```text
<markup>: <checkbox> attribute 'disabled' must be one of: , 0, 1, false, no, off, on, true, yes.
```

## Typed Attributes

The schema checks these formats where a tag declares them.

| Type | Format |
|---|---|
| month | `YYYY-MM` |
| date | `YYYY-MM-DD` |
| time | `HH:MM` or `HH:MM:SS` |
| float | A decimal number |

## Tag Reference

The built-in registry defines 92 tags.

| Group | Tags |
|---|---|
| Containers and layout | `div`, `section`, `main`, `form`, `header`, `hgroup`, `center`, `nav`, `row`, `hstack`, `vstack`, `grid`, `column` |
| Text and inline | `a`, `b`, `cite`, `code`, `em`, `i`, `s`, `small`, `span`, `strong`, `sub`, `sup`, `u`, `p`, `pre`, `marquee`, `title`, `br`, `h1`, `h2`, `h3`, `h4`, `h5`, `h6`, `label`, `link`, `hr`, `details`, `summary` |
| Form controls | `button`, `input`, `textarea`, `checkbox`, `switch`, `date-picker`, `time-picker`, `calendar-picker`, `dropdown`, `dropdown-option`, `radio`, `radio-group` |
| Data | `table`, `data-grid`, `canvas-diagram`, `cell`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` |
| Navigation | `tabs`, `tab`, `tree-view`, `tree-item`, `ul`, `ol`, `menu`, `li`, `accordion`, `accordion-item`, `dialog`, `modal`, `command-palette`, `command-option` |
| Feedback | `toast`, `notification`, `progress`, `spinner`, `badge`, `status`, `alert`, `log-viewer`, `line`, `sparkline`, `markdown` |

The `input` tag accepts the types `text`, `password`, and `radio`.

## Component Attributes

Some tags accept more attributes. The parser rejects any attribute that the tag does not list.

| Tag | Extra attributes |
|---|---|
| `alert` | `text`, `severity` (`info`, `success`, `warning`, `warn`, `error`) |
| `badge` | `text` |
| `toast`, `notification` | `text`, `severity` (`info`, `success`, `warning`, `warn`, `error`) |
| `command-palette` | `onchange` |
| `ul`, `menu` | `onchange` |
| `ol` | `onchange`, `start`, `reversed`, `type` |
| `tree-view` | `label`, `onchange` |
| `table` | `name`, `on-row-select`, `on-sort`, `disabled`, `border` |
| `markdown` | `text` |
| `tabs` | `name`, `disabled`, `onchange` |
| `progress` | `total`, `value`, `show-percentage`, `show-eta` |
| `dialog` | `title` |
| `sparkline` | `data` |
| `status` | `text` |
| `log-viewer` | `highlight`, `auto-scroll` (`true` or `false`) |
| `textarea` | `name`, `value`, `disabled`, `required`, `readonly` |
| `dropdown` | `prompt`, `allow-blank`, `value`, `disabled`, `name`, `required`, `readonly` |

The `form` tag does not accept `name`. The parser rejects it with `Unsupported attribute 'name' on <form>.`. The `form` tag uses only the common attributes plus its event attributes. See the [component catalog](architecture/tui-component-catalog.md).


## Template Bindings

Template files use these rules.

| Syntax | Meaning |
|---|---|
| `{{ name }}` | Insert the value of `name`. |
| `{{ a.b }}` | Insert a nested value. |
| `<if when="name">` | Include the children when `name` is true. |
| `<for each="item in items">` | Repeat the children for each item. Inside the loop, use `item` and `item_index`. |

Rules:

1. Provide a value for every binding. A missing value raises `missing binding value for '<name>'`.
2. Pass a list to `<for each>`. Other types raise an error.
3. `<if when>` is true only for a truthy value.
4. A file that `BsmlTemplateEngine.render_template` reads must use `<template>` as its root.

## Valid Example

This example uses a section, a form, a button with an event, a dropdown, a checkbox, and a table with a row event. Both the runtime validator and the parser accept it.

```html
<section id="profile-screen" class="panel">
  <h2>Profile</h2>
  <form id="profile-form" onsubmit="save_profile">
    <input id="display-name" type="text" value="Ana">
    <dropdown id="role" prompt="Select a role">
      <dropdown-option value="admin">Administrator</dropdown-option>
      <dropdown-option value="viewer">Viewer</dropdown-option>
    </dropdown>
    <checkbox id="notify">Send alerts</checkbox>
    <button id="save" onclick="save_profile">Save &amp; close</button>
  </form>
  <table id="members" on-row-select="open_member">
    <thead><tr><th>Name</th><th>Role</th></tr></thead>
    <tbody><tr><td>Ana</td><td>Administrator</td></tr></tbody>
  </table>
</section>
```

## Invalid Example

This example uses a tag that the registry does not define.

```html
<section>
  <gizmo id="status-line">Ready</gizmo>
</section>
```

The parser stops with this error:

```text
MarkupError: Unsupported element <gizmo>.
```

This example closes a `span` with a `div` tag.

```html
<section>
  <span>Ready</div>
</section>
```

The parser stops with this error:

```text
MarkupError: Mismatched closing tag </div>; expected </span>.
```

## Other Parser and Validator Errors

| Error text | Cause |
|---|---|
| `Unsupported attribute 'foo' on <span>.` | The tag does not accept the attribute. |
| `Duplicate attribute 'class' on <span>.` | The attribute is written twice. |
| `Void element <br> must not have a closing tag.` | A void element has a closing tag. |
| `Unclosed element <section>.` | The document ends before the element closes. |
| `<markup>: <li> must be a direct child of one of: menu, ol, ul (found under <section>)` | A child tag has the wrong parent. |
| `<markup>: <dropdown-option> must be a direct child of one of: dropdown (found under <section>)` | A child tag has the wrong parent. |
| `<markup>: elements with events must declare an 'id' attribute.` | An event attribute has no `id`. |

## Related Pages

- [TUI runtime](architecture/tui.md)
- [TUI SDK reference](architecture/tui-sdk-reference.md)
- [TUI component catalog](architecture/tui-component-catalog.md)
