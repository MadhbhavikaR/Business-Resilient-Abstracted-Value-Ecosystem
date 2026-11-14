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

Not verified on a live host: the full set of template features in a running TUI.

## Document Rules

1. Write one root element for each runtime document.
2. Write tag names in lower case. A tag name must match `^[a-z][a-z0-9-]*$`.
3. Write attribute names in lower case.
4. Write each attribute once for each element.
5. Close every element, except a void element.
6. Quote each attribute value with double quotes.

The parser uses the Python `HTMLParser` with HTML syntax. It accepts only the tags and attributes listed in this page.

## Escaping

Use standard HTML entities for special characters.

| To write | Use |
|---|---|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |
| `"` inside a double-quoted value | `&quot;` |

The parser decodes entities in text and in attribute values. Not verified on a live host: the rendered output for each entity in each widget.

## Void Elements

A void element has no closing tag. The verified void elements are:

- `br`
- `input`
- `progress`

Write a void element without a closing tag:

```html
<progress id="upload" total="10" value="3">
```

Do not write `<br></br>`. The parser rejects it.

## Nesting Rules

Some tags accept only specific parents.

| Child tag | Required parent | Verified |
|---|---|---|
| `dropdown-option` | `dropdown` | Yes |
| `li` | `ul`, `ol`, or `menu` | Yes |

A child in the wrong place raises a validator error. The parser alone accepts it. Run the validator for a complete check.

The registry defines other parent rules, for example for `radio`, `tab`, `tree-item`, `accordion-item`, `command-option`, and `line`. Not verified on a live host: each of these rules. Read the parent tag page in the [component catalog](architecture/tui-component-catalog.md) before you use one.

## Common Attributes

The parser accepts these attributes on every tag.

| Attribute | Purpose |
|---|---|
| `id` | Identifies the element. Events need an `id`. |
| `class` | Adds a CSS class for the TCSS stylesheet. |
| `hide`, `show`, `hidden` | Control visibility. Not verified on a live host: the visual result. |
| `title`, `tooltip`, `help`, `suggestion`, `warning`, `error` | Set text for the element. |
| `data-*` | Any attribute name that starts with `data-`. |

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

Not verified on a live host: which events each control fires in a running TUI.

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

The built-in registry defines 91 tags. Each group lists its tags.

| Group | Tags |
|---|---|
| Containers and layout | `div`, `section`, `main`, `form`, `header`, `hgroup`, `center`, `nav`, `row`, `hstack`, `vstack`, `grid`, `column` |
| Text and inline | `span`, `p`, `pre`, `b`, `cite`, `code`, `em`, `i`, `s`, `small`, `strong`, `sub`, `sup`, `u`, `marquee`, `title`, `br`, `h1`, `h2`, `h3`, `h4`, `h5`, `h6`, `label`, `a`, `link`, `hr`, `details`, `summary` |
| Form controls | `button`, `input`, `textarea`, `checkbox`, `switch`, `date-picker`, `time-picker`, `calendar-picker`, `dropdown`, `radio-group` |
| Data | `table`, `data-grid`, `row`, `cell`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` |
| Navigation | `tabs`, `tree-view`, `ul`, `ol`, `menu`, `li`, `accordion`, `dialog`, `modal`, `command-palette` |
| Feedback | `toast`, `notification`, `progress`, `spinner`, `badge`, `status`, `alert`, `log-viewer`, `sparkline`, `markdown` |

The `input` tag accepts the types `text`, `password`, and `radio`.

## Component Attributes

Some tags accept more attributes. The validator rejects any attribute that the tag does not list.

| Tag | Extra attributes |
|---|---|
| `alert` | `text`, `severity` (`info`, `success`, `warning`, `warn`, `error`) |
| `badge` | `text` |
| `toast`, `notification` | `text`, `severity` |
| `command-palette` | `onchange` |
| `ul`, `ol`, `menu` | `onchange` |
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

The `form` tag does not accept `name`. The runtime parser rejects it. The `form` tag uses only the common attributes plus its event attributes. See the [component catalog](architecture/tui-component-catalog.md).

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

Not verified on a live host: the rendered layout and the event delivery for this example.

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
