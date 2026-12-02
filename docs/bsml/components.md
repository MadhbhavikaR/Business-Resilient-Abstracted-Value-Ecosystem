# BSML components

This page lists the built-in tags and their additional attributes.

## Tag reference

The built-in registry defines the tags listed below.

| Group | Tags |
|---|---|
| Containers and layout | `div`, `section`, `main`, `form`, `header`, `hgroup`, `center`, `nav`, `row`, `hstack`, `vstack`, `grid`, `column` |
| Text and inline | `a`, `b`, `cite`, `code`, `em`, `i`, `s`, `small`, `span`, `strong`, `sub`, `sup`, `u`, `p`, `pre`, `marquee`, `title`, `br`, `h1`, `h2`, `h3`, `h4`, `h5`, `h6`, `label`, `link`, `hr`, `details`, `summary` |
| Form controls | `button`, `input`, `textarea`, `checkbox`, `switch`, `date-picker`, `time-picker`, `calendar-picker`, `dropdown`, `dropdown-option`, `radio`, `radio-group` |
| Data | `table`, `data-grid`, `canvas-diagram`, `cell`, `caption`, `colgroup`, `col`, `thead`, `tbody`, `tfoot`, `tr`, `th`, `td` |
| Navigation | `tabs`, `tab`, `tree-view`, `tree-item`, `ul`, `ol`, `menu`, `li`, `accordion`, `accordion-item`, `dialog`, `modal`, `command-palette`, `command-option` |
| Feedback | `toast`, `notification`, `progress`, `spinner`, `badge`, `status`, `alert`, `log-viewer`, `line`, `sparkline`, `markdown` |

The `input` tag accepts the types `text`, `password`, and `radio`.

## Additional attributes

The parser rejects an attribute that the selected tag does not support.

| Tag | Additional attributes |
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

The `form` tag does not accept `name`. It accepts common attributes and event attributes only.

## Valid example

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
</section>
```

## Common errors

| Error | Cause |
|---|---|
| `Unsupported element <gizmo>.` | The registry does not define the tag. |
| `Unsupported attribute 'foo' on <span>.` | The tag does not accept the attribute. |
| `Duplicate attribute 'class' on <span>.` | The element declares the same attribute twice. |
| `Unclosed element <section>.` | The document ends before the element closes. |
| `Void element <br> must not have a closing tag.` | A void element has a closing tag. |
| `elements with events must declare an 'id' attribute` | An event attribute has no element ID. |

## Related pages

- [Syntax and structure](./syntax.md)
- [Events](./events.md)
- [TUI component catalogue](../architecture/tui-component-catalog.md)
