# canvas:render

## Synopsis

`brave exec --extension extensions/brave_tui canvas:render --file <path> [--zoom auto|overview|compact|normal|detailed] [--width <cells>] [--height <rows>] [--theme default|monochrome|ascii|high-contrast] [--ascii true|false] [--arrow-style filled|open|chevron] [--color auto|always|never] [--wrap true|false] [--layout layered] [--direction source|TB|BT|LR|RL] [--encoding <codec>] [--json]`

## Description

Read a Mermaid diagram from a file. Print a text diagram to standard output. The command does not start the TUI and does not wait for input.

Pass `--file <path>`. The command reads only from this file. The flag is required.

The command prints a `warning:` line for each non-fatal notice. A diagram with more than 500 nodes adds a warning.

## Inputs

| Flag | Type | Default | Choices | Required |
|---|---|---|---|---|
| `--file` | text | none | file path | yes |
| `--zoom` | choice | `canvas_default_zoom` setting, `auto` | `auto`, `overview`, `compact`, `normal`, `detailed` | no |
| `--width` | integer | none (no limit) | 1 or more | no |
| `--height` | integer | none (no limit) | 1 or more | no |
| `--theme` | choice | `canvas_default_theme` setting, `default` | `default`, `monochrome`, `ascii`, `high-contrast` | no |
| `--ascii` | choice | `false` | `true`, `false` | no |
| `--arrow-style` | choice | `filled` | `filled`, `open`, `chevron` | no |
| `--color` | choice | `auto` | `auto`, `always`, `never` | no |
| `--wrap` | choice | `true` | `true`, `false` | no |
| `--layout` | choice | `layered` | `layered` | no |
| `--direction` | choice | `source` | `source`, `TB`, `BT`, `LR`, `RL` | no |
| `--encoding` | text | `utf-8` | any Python codec name | no |
| `--json` | flag | off | none | no |

The settings `canvas_default_zoom` and `canvas_default_theme` in `config.yaml` set the defaults for `--zoom` and `--theme`. A command-line value overrides a setting.

## Valid Combinations

| Axis | Values | Effect |
|---|---|---|
| Zoom | `auto` or one level | `auto` tries `normal`, then `compact`, then `overview`. It uses the first level that fits `--width` and `--height`. A single level renders at that level or fails. |
| Glyphs | `--ascii false` or `--ascii true` | Unicode box characters and arrows, or only ASCII characters. |
| Arrowhead | `filled`, `open`, `chevron` | Selects the Unicode arrowhead shape without changing edge direction. ASCII uses `>`, `<`, `^`, and `v`. |
| Color | `auto`, `always`, `never` | `auto` adds color only when standard output is a terminal. `always` adds ANSI color. `never` adds no color. |
| Theme | 4 values | Sets the color palette and styles. |
| Wrap | `true` or `false` | `true` wraps long labels over lines. `false` cuts them with an ellipsis. |
| Size | none, width, height, or both | No limit, or the diagram must fit the limit. |
| Direction | `source`, `TB`, `BT`, `LR`, `RL` | `source` keeps the direction in the Mermaid header. Other values replace it. |

The axes multiply. For example, 5 zoom values × 2 glyph sets × 3 color modes × 4 themes × 2 wrap modes give 240 combinations. Zoom and size limits change the layout. Glyphs, color, theme, and wrap change only the characters and styles.

## Examples

1. Render a file with the default settings.
   `brave exec --extension extensions/brave_tui canvas:render --file architecture.mmd`
   Result: a Unicode diagram at the largest zoom level that fits.

2. Render in ASCII mode.
   `brave exec --extension extensions/brave_tui canvas:render --file architecture.mmd --ascii true`
   Result: an ASCII-only diagram.

3. Render at compact zoom with a width limit.
   `brave exec --extension extensions/brave_tui canvas:render --file commerce.mmd --zoom compact --width 80`
   Result: a diagram at most 80 cells wide.

## Errors

| Cause | Error text | Fix | Exit code |
|---|---|---|---|
| `--file` is not set | `error: missing required input(s) for canvas:render: file. fix: brave exec canvas:render --file <value>` | Pass `--file <path>`. | 2 |
| A choice is not listed | `error: argument --zoom: invalid choice: 'bogus' ...` | Pass a listed value. | 2 |
| `--width` or `--height` is not a whole number | `ValueError: width must be a whole number, got 'x'. fix: pass a width of 1 or more.` | Pass a number of 1 or more. | — |
| File is missing or cannot be read | `InputError: Cannot read <path>: ...` `fix: Pass the path of an existing, readable Mermaid file.` | Pass the path of an existing, readable file. | 5 |
| File is not valid for `--encoding` | `InputError: Cannot decode <path> as <encoding>.` | Save the file as UTF-8, or pass a valid `--encoding` name. | 5 |
| Mermaid syntax or support error | `MermaidParseError: ... line N, column M` | Fix the line shown. | 2 |
| Layout is not `layered` | `UnsupportedSyntaxError: Layout 'x' is not supported.` | Pass `--layout layered`. | 3 |
| Layout fails | `LayoutError: ...` | Simplify the diagram. | 4 |
| No zoom level fits the size limit | `TerminalSizeError: The diagram does not fit the 5 by unlimited limit.` `fix: Increase --width or --height, or pass a smaller --zoom level.` | Raise `--width` or `--height`, or pass a smaller `--zoom`. | 6 |

## Limits

- Supported types: ``flowchart` or `graph`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, `sequenceDiagram`, `mindmap`, `architecture-beta`, and `block-beta`.
- A sequence diagram ignores `--zoom` and `--layout`. It rejects `--direction` other than `source`.
- Only the `layered` layout exists.
- Shapes `{}` (diamond) and `{{}}` (hexagon) draw with square corners. Mindmap, architecture, and block components use stable semantic IDs and the same graph renderer as flowcharts. Block columns and spacer directives are advisory and are not reproduced exactly. Timeline, gantt, and kanban use a render-only text layout; they do not have interactive graph geometry.
- The command has no output file or search option.
- The interactive viewer is in [canvas:tui](canvas-tui.md).

## See Also

[canvas:validate](canvas-validate.md), [canvas:tui](canvas-tui.md)
