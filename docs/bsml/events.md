# BSML events

This page explains how markup events call handlers in the BRAVE terminal interface.

## Event attributes

An event attribute names the handler that the host calls when an event occurs. Its value is the handler name.

| Attribute | When it fires |
|---|---|
| `onclick` | The element is clicked or a button is pressed. |
| `ondblclick` | The element is double-clicked. |
| `oninput` | The text of an input changes. |
| `onchange` | The value of a control changes. |
| `onfocus` | The element gets focus. |
| `onkeydown`, `onkeyup` | A key is pressed or released on the element. |
| `onsubmit`, `onreset`, `oninvalid` | A form action or validation failure occurs. |
| `onmouseover`, `onmouseout`, `onmouseenter`, `onmouseleave` | The pointer moves over or away from the element. |
| `onload`, `onscroll` | The element loads or scrolls. |
| `on-row-select`, `on-sort` | A table row is selected or a column is sorted. Only `table` accepts these two attributes. |

Every element with an event attribute must have an `id`. The validator rejects an event attribute without an `id`.

## Event data

The host passes each event to a handler as a `UIEvent`.

| Field | Type | Meaning |
|---|---|---|
| `name` | string | Handler name from the event attribute. |
| `element_id` | string or none | Element `id`. |
| `value` | string or none | Current value or event data. |

For a table row selection, `value` is JSON with the key `row_id`. For a tab change, it is JSON with the keys `tab_id` and `label`.

If no handler is registered for `name`, the host calls `handle_event` with the same `UIEvent`.

## Example

```html
<button id="save" onclick="save_profile">Save</button>
```

The host calls the `save_profile` handler when the user activates the button.

## Related pages

- [Syntax and structure](./syntax.md)
- [Components](./components.md)
- [TUI SDK reference](../architecture/tui-sdk-reference.md)
