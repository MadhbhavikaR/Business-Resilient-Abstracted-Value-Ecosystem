# Component Playground Manual

Reference manual for the `component-playground` SDK showcase extension.

## Pages

- [Overview walkthrough](overview.md)
- [Snippet catalog and side-by-side rendering](snippets.md)
- [Component showcase (BSML + TCSS)](components.md)
- [CLI output behavior](cli.md)

## Quick command walkthrough

```text
/component-playground:overview
/component-playground:components
/component-playground:playground
/component-playground:next
/component-playground:prev
/component-playground:demo input basic
/component-playground:demo input pattern
/component-playground:demo date-picker schedule
```

Screen composition:

- Page copy and markdown templates are sourced from
  `src/component_playground/playground_screen/components/*.bsml`.
- Python code wires commands, runtime state, and event handling.

## Command line

```shell
brave exec --extension ./examples/extensions/component-playground component-playground:components
```

Lists the component types the playground documents. Add `--json` for a machine-readable envelope.
