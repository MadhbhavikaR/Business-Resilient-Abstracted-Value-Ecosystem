# /component-playground component pages

## Synopsis

`/component-playground:components`

`/component-playground:playground`

`/component-playground:next`

`/component-playground:prev`

`/component-playground:demo <component> <usecase>`

## Description

Shows one component per page with strict validation and navigation controls.
Each page is split into two panes:

- Left: **accordion-based usecases** with rendered component previews and per-usecase run action. The page uses a pastel theme with rounded borders. The workspace scrollbar shows when more content is below.
- Right: copy-ready BSML, TCSS, Python logic, and event payload examples

Component page chrome text is loaded from per-component BSML files in
`src/component_playground/playground_screen/components/` (for example `page-header.bsml` and
`page-notes.bsml`) and then combined with runtime page data.

The showcase covers all currently supported TUI component tags, including:

- form controls
- picker controls (`date-picker`, `time-picker`, `calendar-picker`)
- table and editable grid
- navigation + overlay-oriented controls
- feedback + visualization controls

## Baseline vs Variant usecases

Every component page includes **baseline** and **variant** usecases:

- **Baseline** demonstrates the default/starting behavior.
- **Variant** demonstrates a materially different configuration (different values,
  additional tabs/items, alternate actions, or different progress/health state).

This is intentional so extension authors can compare behaviors, not just labels.

## Notes on key components

- **table**: row-oriented, read-only preview semantics.
- **data-grid**: cell-oriented grid preview semantics with denser data shape.
- **tabs**: each tab includes explicit content, not title-only placeholders.
- **tree-view**: renders hierarchical branch/item data from a `tree` mapping.
- **dialog/modal**: previews include title, body, and action rows.
- **command-palette**: previews available command options as a selectable list.
- **progress**: renders a native Textual `ProgressBar` (0–100) with percentage; `size` sets the bar width in cells.
- **spinner**: renders current frame symbol + status text.
- **badge/status/alert/toast/notification**: render type-specific labeled feedback.

`/component-playground:playground` starts at the first component page.
Use keyboard `p` and `n`, or `/component-playground:prev` and
`/component-playground:next`, to move page-by-page.

`/component-playground:demo <component> <usecase>` opens an interactive form for
that specific usecase and renders captured output with the same layout flow.

For all form-capable demos, field feedback is automatic and inline:

- red: validation errors (blocks submit)
- yellow: warnings
- green: suggestions/tooltips

For component preview cards (left pane), tooltip/warning/error/suggestion metadata
defined on preview fields is also rendered below the preview widget using the same
severity colors.
