# BSML syntax and structure

This page explains the rules for valid BSML markup.

## Binding layers

BRAVE uses three binding layers. Each layer has its own syntax.

| Layer | Where it applies | Syntax |
|---|---|---|
| Runtime markup | Screens parsed by `brave_tui_sdk` | Static markup. |
| Template files | Files rendered by `BsmlTemplateEngine` | `{{ name }}`, `{{ a.b }}`, `<if>`, and `<for>`. |
| Workspace screens | Markup read by `open_workspace_screen` | `${key}`. |

Use `{{ name }}` in template files. Use `${key}` only in markup read by `open_workspace_screen`. The host fills each workspace binding from the `model` argument and escapes the value for XML.

## Document rules

1. Write each attribute once on each element.
2. Close every element except a void element.
3. Use only tags and attributes from the [component reference](./components.md).
4. Give every element with an event attribute an `id`.

The parser uses HTML syntax. The validator checks the allowed tags, attributes, and parent-child rules.

## Escaping

Use HTML entities for special characters.

| Character | Write |
|---|---|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |
| `"` inside a double-quoted value | `&quot;` |

The parser decodes entities in text and attribute values.

## Void elements

A void element has no closing tag. The built-in void elements are:

`br`, `calendar-picker`, `col`, `date-picker`, `hr`, `input`, `link`, `progress`, `sparkline`, `spinner`, `switch`, and `time-picker`.

Example:

```html
<progress id="upload" total="10" value="3">
```

Do not add a closing tag to a void element. The parser reports an error.

## Nesting rules

| Child tag | Required parent |
|---|---|
| `dropdown-option` | `dropdown` |
| `li` | `ul`, `ol`, or `menu` |
| `radio` | `radio-group` |
| `tab` | `tabs` |
| `tree-item` | `tree-view` or another `tree-item` |

The parser accepts the markup structure. The validator checks whether each child has a valid parent.

## Common attributes

The parser accepts these attributes on every tag:

| Attribute | Purpose |
|---|---|
| `id` | Identifies the element. Event attributes require it. |
| `class` | Sets the CSS class. |
| `hidden` | Hides the element when true. |
| `title`, `tooltip`, `help`, `suggestion`, `warning`, `error` | Text displayed by the element or host. |
| `data-*` | Custom data attributes. |
| Event attributes | See [Events](./events.md). |

## Boolean and typed values

Boolean attributes accept: empty text, `0`, `1`, `true`, `false`, `yes`, `no`, `on`, or `off`.

Typed attributes use these formats when the tag declares the type:

| Type | Format |
|---|---|
| `month` | `YYYY-MM` |
| `date` | `YYYY-MM-DD` |
| `time` | `HH:MM` or `HH:MM:SS` |
| `float` | Decimal number |

## Related pages

- [Components](./components.md)
- [Events](./events.md)
- [Templates](./templates.md)
