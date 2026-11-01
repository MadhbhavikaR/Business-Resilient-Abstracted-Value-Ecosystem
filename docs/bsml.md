# BSML Supported Tags

BSML is the framework’s view language.  
Use BSML files for screen structure/content, and use Python for state, bindings, and event wiring.

## Authoring model

- **View in BSML**: layout, labels, copy, component structure.
- **Logic in Python**: event handlers, data loading, state transitions, command flow.
- **Preferred naming**: use HTML-like tags where available (`ul/li`, `thead/tr/th/td`, `header`, `h1..h6`, etc.).
- **No duplicate list aliases**: list rendering uses HTML-native `ul`/`ol`/`menu` + `li`.

## Event attributes (framework-wide)

These event attributes are supported on components with IDs:

- `onfocus`, `onclick`, `ondblclick`
- `oninput`, `onchange`
- `onkeydown`, `onkeyup`
- `onsubmit`, `onreset`, `oninvalid`
- `onmouseover`, `onmouseout`
- `onmouseenter`, `onmouseleave`
- `onload`, `onscroll`
- table-only: `on-row-select`, `on-sort`

Use only DOM-style event attributes (for example `onchange`, not `on-change`).

## Core document/layout tags

- `div`, `section`, `main`, `form`, `header`, `hgroup`, `center`
- `grid`, `hstack`, `vstack`
- `hr`, `br`
- `title`, `link`

## Text/inline tags

- `h1`, `h2`, `h3`, `h4`, `h5`, `h6`
- `p`, `span`, `pre`
- `b`, `strong`, `em`, `i`, `u`, `s`, `small`, `sub`, `sup`
- `code`, `cite`
- `marquee`

## Input/form tags

- `label` (supports `for`)
- `input`, `textarea`, `button`
- `checkbox`, `switch`
- `select`, `option`
- `radio-group`, `radio`
- `date-picker`, `time-picker`, `calendar-picker`

## List/navigation tags

Preferred HTML-like tags:

- `ul`, `ol`, `menu`, `li`

Also supported:

- `tabs`, `tab`
- `tree-view`, `tree-item`
- `accordion`, `accordion-item`
- `command-palette`, `command-option`

## Table tags

### HTML-like table tags (preferred)

- `table`, `caption`, `colgroup`, `col`
- `thead`, `tbody`, `tfoot`
- `tr`, `th`, `td`

### Legacy table tags (still supported)

- `column`, `row`, `cell`
- `data-grid` (editable grid behavior)

## Feedback/telemetry tags

- `toast`, `notification`
- `progress`, `spinner`
- `badge`, `status`
- `alert`
- `log-viewer`, `line`
- `sparkline`

## Notes

- Tooltips can be declared with `tooltip` or `title` attributes (plus `help`/`suggestion` metadata).
- Common utility attributes on all elements:
  - `id`
  - `class` (maps to TCSS classes)
  - `hide`, `show`, `hidden` (visibility control)
- Input ergonomics:
  - text/password/radio types supported through `input type="..."`
  - text constraints supported: `required`, `minlength`, `maxlength`, `size`
- Button ergonomics:
  - `value` is accepted and used as fallback label when inner text is empty.
- For new screens, keep static copy inside BSML templates and pass only data bindings from Python.
