# brave_tui API Reference

## Canvas commands

Run each command with `brave exec --extension extensions/brave_tui <command> --<flag> <value> ...`. Each input is a `--flag`, for example `--file`, `--zoom`, or `--ascii`.

| Command | Purpose | Help |
|---|---|---|
| `canvas:render` | Render a Mermaid flowchart as text. | [canvas-render.md](../resources/help/canvas-render.md) |
| `canvas:validate` | Check a Mermaid flowchart. | [canvas-validate.md](../resources/help/canvas-validate.md) |
| `canvas:tui` | Open an interactive viewer for a Mermaid flowchart. Needs a terminal. | [canvas-tui.md](../resources/help/canvas-tui.md) |

### Inputs

| Input | Commands | Default | Choices |
|---|---|---|---|
| `file` | both | none (required) | file path |
| `encoding` | both | `utf-8` | Python codec name |
| `zoom` | render | `canvas_default_zoom` setting | `auto`, `overview`, `compact`, `normal`, `detailed` |
| `width` | render | no limit | whole number, 1 or more |
| `height` | render | no limit | whole number, 1 or more |
| `theme` | render | `canvas_default_theme` setting | `default`, `monochrome`, `ascii`, `high-contrast` |
| `ascii` | render | `false` | `true`, `false` |
| `color` | render | `auto` | `auto`, `always`, `never` |
| `wrap` | render | `true` | `true`, `false` |
| `layout` | render | `layered` | `layered` |

### Settings

| Key | Default | Choices |
|---|---|---|
| `canvas_default_theme` | `default` | `default`, `monochrome`, `ascii`, `high-contrast` |
| `canvas_default_zoom` | `auto` | `auto`, `overview`, `compact`, `normal`, `detailed` |

A command-line value overrides a setting.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 2 | Mermaid parse error, or a missing or invalid flag |
| 3 | Unsupported diagram or layout |
| 4 | Layout failure |
| 5 | Input error (missing, unreadable, or undecodable file) |
| 6 | Terminal too small for any zoom level |

### Limits

- Supported types: `flowchart` or `graph`, `stateDiagram-v2`, `erDiagram`, `classDiagram`, and `sequenceDiagram`.
- Only the `layered` layout exists.
- Diamond and hexagon shapes draw with square corners.
- Wide East Asian characters can misalign the diagram.
