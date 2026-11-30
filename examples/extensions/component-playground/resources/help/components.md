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

- Left: **accordion-based usecases** with rendered component previews and per-usecase run action.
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

Each usecase title names its role: `Baseline: <component>` or `Variant: <component>`.
Each variant shows a **What differs** line that explains the change in one sentence.
The Screen py and Usage tabs in the right pane follow the selected usecase.

The sample values for the baseline, the variant, and the `/component-playground:demo` form
come from one table: `GENERIC_USECASE_VALUES` in `component_samples.py`.
Change a value in that table to change the page and the form together.

`time-picker` shows a different start time in the variant.

## Interactive demo fields

The `/component-playground:demo` form uses picker fields for date and time values:

- `date` opens a date input (`YYYY-MM-DD`).
- `time` opens a time input (`HH:MM`, 24-hour).
- `calendar` opens a month select that shows the days of one month.

Each picker value must match its regex. The form shows an inline error when it does not, and blocks submit.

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
- **mermaid**: draws a Mermaid diagram as text through `sdk.canvas.render_mermaid`. The baseline keeps the source direction and Unicode glyphs. The variant uses `TB` and ASCII glyphs. The sized example sets `zoom="compact"`, `width=40`, and `height=12` so the diagram fits the limits. The state, ER, class, and sequence examples show each further diagram type. Each mermaid usecase has an **Open interactive view** button. Press Enter on it, or click it, to open the full viewer with the same source and limits. Press `q` or Escape to close the viewer. Outside the TUI, the page shows a placeholder instead of a diagram.

`/component-playground:diagram` opens an interactive Mermaid diagram in a workspace screen. Arrow keys, `h`, `j`, `k`, `l`, and `Tab` move the selection. Press `v` to open the full viewer. The example uses `sdk.canvas.attach_diagram` in the `ready` event and `sdk.canvas.open_viewer` on the button.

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
