# canvas:tui

## Synopsis

`brave exec --extension extensions/brave_tui canvas:tui --file <path> [--zoom auto|overview|compact|normal|detailed] [--theme default|monochrome|ascii|high-contrast] [--ascii true|false] [--arrow-style filled|open|chevron] [--layout layered] [--direction source|TB|BT|LR|RL] [--reduced-motion true|false] [--encoding <codec>]`

## Description

Open an interactive viewer for a Mermaid diagram in a terminal. Move a selection between nodes, zoom, search, and inspect a node. In a sequence diagram, move through the messages and notes in order. Mindmaps, architecture components, and block nodes expose the same selection and drill-down controls as flowcharts. Timeline, gantt, and kanban are render-only; use canvas:render for those types. The viewer needs a terminal. It exits with code 6 when standard output is not a terminal.

Pass `--file <path>`. The viewer reads only from this file. The flag is required.

## Inputs

| Flag | Type | Default | Choices | Required |
|---|---|---|---|---|
| `--file` | text | none | file path | yes |
| `--zoom` | choice | `canvas_default_zoom` setting, `auto` | `auto`, `overview`, `compact`, `normal`, `detailed` | no |
| `--theme` | choice | `canvas_default_theme` setting, `default` | `default`, `monochrome`, `ascii`, `high-contrast` | no |
| `--ascii` | choice | `false` | `true`, `false` | no |
| `--arrow-style` | choice | `filled` | `filled`, `open`, `chevron` | no |
| `--layout` | choice | `layered` | `layered` | no |
| `--direction` | choice | `source` | `source`, `TB`, `BT`, `LR`, `RL` | no |
| `--reduced-motion` | choice | `false` | `true`, `false` | no |
| `--encoding` | text | `utf-8` | any Python codec name | no |

The settings `canvas_default_zoom` and `canvas_default_theme` in `config.yaml` set the defaults for `--zoom` and `--theme`. A command-line value overrides a setting.

## Keys

| Key | Action |
|---|---|
| Arrow keys or `h`, `j`, `k`, `l` | Move the selection to the neighbour node in that direction. |
| `Tab` | Select the next node in reading order. |
| `Enter` | Show the inspector for the selected node. |
| Mouse click | Select the node under the pointer. |
| Double-click | Show the inspector for the node under the pointer. |
| `+` or `=` | Zoom in one level. |
| `-` | Zoom out one level. |
| `r` | Reset the zoom to the start level. |
| `/` | Open the search box. Type a label and press Enter to select the first match. |
| `Escape` | Close the search box. When the search box is closed, close the viewer. |
| `a` | Turn the selection blink on or off. |
| Mouse wheel | Scroll the diagram. |
| `q` | Quit. |

## Valid Combinations

| Axis | Values | Effect |
|---|---|---|
| Zoom | `auto` or one level | `auto` starts at `normal`. Zoom keys move one level at a time. |
| Reduced motion | `true` or `false` | `true` starts with the selection blink off. The `a` key still toggles it. |
| Direction | 5 values | Sets the flow direction. `source` keeps the direction in the Mermaid header. |
| Glyphs | `--ascii false` or `true` | Unicode or ASCII characters. |
| Arrowhead | `filled`, `open`, `chevron` | Changes arrowhead shape without changing direction. |

## Examples

1. Open a diagram in the viewer.
   `brave exec --extension extensions/brave_tui canvas:tui --file architecture.mmd`
   Result: the viewer opens in the terminal.

2. Open a left-to-right view with reduced motion.
   `brave exec --extension extensions/brave_tui canvas:tui --file architecture.mmd --direction LR --reduced-motion true`
   Result: the viewer opens with the flow from left to right and no blink.

## Errors

| Cause | Error text | Fix | Exit code |
|---|---|---|---|
| `--file` is not set | `error: missing required input(s) for canvas:tui: file. fix: brave exec canvas:tui --file <value>` | Pass `--file <path>`. | 2 |
| Standard output is not a terminal | `TerminalSizeError: canvas:tui needs an interactive terminal.` `fix: Run canvas:tui in a terminal, or use canvas:render to print the diagram.` | Run the command in a terminal, or use `canvas:render`. | 6 |
| File is missing or cannot be read | `InputError: Cannot read <path>: ...` | Pass the path of an existing, readable Mermaid file. | 5 |
| Mermaid syntax or support error | `MermaidParseError: ... line N, column M` | Fix the line shown. | 2 |

## Limits

- Supported types: ``flowchart` or `graph`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, `sequenceDiagram`, `mindmap`, `architecture-beta`, and `block-beta`.
- A sequence diagram ignores `+`, `-`, and `r`. Its events are selected with `Tab` and the arrow keys, and the selected event is highlighted.
- The viewer does not write a file. Use `canvas:render` for text output.
- Shapes `{}` (diamond) and `{{}}` (hexagon) draw with square corners.

## See Also

[canvas:render](canvas-render.md), [canvas:validate](canvas-validate.md)
