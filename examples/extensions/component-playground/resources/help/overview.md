# component-playground overview

`component-playground` is the primary reference extension for BRAVE SDK consumers.

Use these commands in TUI:

- `/component-playground:overview` — open this extension's capability map in the workspace
- `/component-playground:snippets` — show the snippet catalog
- `/component-playground:snippet <key>` — render one curated snippet as **preview + code**
- `/component-playground:components` — render the full BSML/TCSS component showcase contract
- `/component-playground:playground` — open one-component-per-page walkthrough
- `/component-playground:next` and `/component-playground:prev` — move page-by-page
- `/component-playground:demo <component> <usecase>` — run one usecase validation form

The extension also registers capability `component.playground.preview`, so other extensions
can request snippet markdown programmatically.

## Form validation and feedback

Interactive demo forms use framework-provided validation and inline feedback:

- errors are shown in **red** below the field
- warnings are shown in **yellow** below the field
- suggestions/tooltips are shown in **green** below the field

Developers can define validation with BSML attributes (`required`, `pattern`,
`minlength`, `maxlength`, `min`, `max`) and/or provide a popup validator. The runtime executes validation
automatically on field changes and submit.
